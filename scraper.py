"""
Instagram Post Scraper
Coleta métricas relevantes de postagens de um perfil público.
"""

import instaloader
import pandas as pd
from datetime import datetime
from typing import Optional


class InstagramScraper:
    def __init__(self, username: Optional[str] = None, password: Optional[str] = None):
        self.loader = instaloader.Instaloader(
            download_pictures=False,
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            compress_json=False,
        )
        if username and password:
            self.loader.login(username, password)

    def scrape_profile(self, target_username: str, max_posts: int = 50) -> list[dict]:
        """
        Coleta dados de postagens de um perfil público.

        Args:
            target_username: username do perfil alvo
            max_posts: número máximo de posts a coletar

        Returns:
            Lista de dicionários com métricas de cada post
        """
        profile = instaloader.Profile.from_username(
            self.loader.context, target_username
        )

        posts_data = []
        count = 0

        for post in profile.get_posts():
            if count >= max_posts:
                break

            engagement_rate = self._calc_engagement(
                likes=post.likes,
                comments=post.comments,
                followers=profile.followers,
            )

            data = {
                # Identificação
                "shortcode": post.shortcode,
                "url": f"https://www.instagram.com/p/{post.shortcode}/",
                "tipo": self._post_type(post),
                "data_publicacao": post.date_utc.strftime("%Y-%m-%d %H:%M:%S"),
                # Métricas numéricas principais
                "curtidas": post.likes,
                "comentarios": post.comments,
                "visualizacoes": post.video_view_count if post.is_video else None,
                "engajamento_%": round(engagement_rate, 4),
                # Contexto do perfil
                "perfil": profile.username,
                "seguidores": profile.followers,
                "seguindo": profile.followees,
                "total_posts_perfil": profile.mediacount,
                # Conteúdo
                "legenda": post.caption if post.caption else "",
                "hashtags": list(post.caption_hashtags),
                "mencoes": list(post.caption_mentions),
                "localizacao": post.location.name if post.location else None,
                "is_video": post.is_video,
                "acessibilidade_texto": post.accessibility_caption,
            }
            posts_data.append(data)
            count += 1

        return posts_data

    def to_dataframe(self, posts: list[dict]) -> pd.DataFrame:
        return pd.DataFrame(posts)

    def to_csv(self, posts: list[dict], filename: str) -> str:
        df = self.to_dataframe(posts)
        df.to_csv(filename, index=False, encoding="utf-8-sig")
        return filename

    def to_json(self, posts: list[dict], filename: str) -> str:
        df = self.to_dataframe(posts)
        df.to_json(filename, orient="records", force_ascii=False, indent=2)
        return filename

    def summary(self, posts: list[dict]) -> dict:
        """Retorna um resumo estatístico dos posts coletados."""
        if not posts:
            return {}

        df = self.to_dataframe(posts)
        numeric = df[["curtidas", "comentarios", "visualizacoes", "engajamento_%"]].apply(
            pd.to_numeric, errors="coerce"
        )

        return {
            "total_posts": len(posts),
            "periodo": {
                "inicio": df["data_publicacao"].min(),
                "fim": df["data_publicacao"].max(),
            },
            "curtidas": {
                "total": int(numeric["curtidas"].sum()),
                "media": round(numeric["curtidas"].mean(), 1),
                "max": int(numeric["curtidas"].max()),
                "min": int(numeric["curtidas"].min()),
            },
            "comentarios": {
                "total": int(numeric["comentarios"].sum()),
                "media": round(numeric["comentarios"].mean(), 1),
                "max": int(numeric["comentarios"].max()),
            },
            "visualizacoes": {
                "total": int(numeric["visualizacoes"].sum()),
                "media": round(numeric["visualizacoes"].mean(), 1),
            } if numeric["visualizacoes"].notna().any() else None,
            "engajamento_medio_%": round(numeric["engajamento_%"].mean(), 4),
            "tipos_de_post": df["tipo"].value_counts().to_dict(),
        }

    @staticmethod
    def _post_type(post: instaloader.Post) -> str:
        if post.is_video:
            return "video"
        if post.typename == "GraphSidecar":
            return "carrossel"
        return "imagem"

    @staticmethod
    def _calc_engagement(likes: int, comments: int, followers: int) -> float:
        if followers == 0:
            return 0.0
        return ((likes + comments) / followers) * 100
