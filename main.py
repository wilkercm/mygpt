"""
CLI — Instagram Post Scraper
Uso: python main.py <username> [--max 50] [--output csv|json|ambos]
"""

import argparse
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from scraper import InstagramScraper

console = Console()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Coleta métricas de postagens de um perfil público do Instagram"
    )
    parser.add_argument("username", help="Username do perfil alvo (sem @)")
    parser.add_argument(
        "--max", type=int, default=20, dest="max_posts",
        help="Número máximo de posts a coletar (padrão: 20)"
    )
    parser.add_argument(
        "--output", choices=["csv", "json", "ambos"], default="csv",
        help="Formato de saída (padrão: csv)"
    )
    parser.add_argument("--login", metavar="USER", help="Seu username do Instagram (opcional)")
    parser.add_argument("--senha", metavar="PASS", help="Sua senha do Instagram (opcional)")
    return parser.parse_args()


def print_summary(summary: dict, username: str):
    console.print(Panel(f"[bold cyan]@{username}[/bold cyan]", title="Perfil analisado"))

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta")
    table.add_column("Métrica", style="bold")
    table.add_column("Valor", justify="right")

    table.add_row("Posts coletados", str(summary["total_posts"]))
    table.add_row("Período início", summary["periodo"]["inicio"])
    table.add_row("Período fim", summary["periodo"]["fim"])
    table.add_row("", "")

    table.add_row("[yellow]CURTIDAS[/yellow]", "")
    table.add_row("  Total", f"{summary['curtidas']['total']:,}")
    table.add_row("  Média por post", f"{summary['curtidas']['media']:,.1f}")
    table.add_row("  Máximo", f"{summary['curtidas']['max']:,}")
    table.add_row("  Mínimo", f"{summary['curtidas']['min']:,}")
    table.add_row("", "")

    table.add_row("[yellow]COMENTÁRIOS[/yellow]", "")
    table.add_row("  Total", f"{summary['comentarios']['total']:,}")
    table.add_row("  Média por post", f"{summary['comentarios']['media']:,.1f}")
    table.add_row("  Máximo", f"{summary['comentarios']['max']:,}")
    table.add_row("", "")

    if summary.get("visualizacoes"):
        table.add_row("[yellow]VISUALIZAÇÕES (vídeos)[/yellow]", "")
        table.add_row("  Total", f"{summary['visualizacoes']['total']:,}")
        table.add_row("  Média", f"{summary['visualizacoes']['media']:,.1f}")
        table.add_row("", "")

    table.add_row(
        "[green]Engajamento médio[/green]",
        f"[green]{summary['engajamento_medio_%']:.2f}%[/green]"
    )
    table.add_row("", "")

    table.add_row("[yellow]TIPOS DE POST[/yellow]", "")
    for tipo, qtd in summary["tipos_de_post"].items():
        table.add_row(f"  {tipo}", str(qtd))

    console.print(table)


def main():
    args = parse_args()

    console.print(f"\n[bold]Iniciando coleta:[/bold] @{args.username} — até {args.max_posts} posts\n")

    try:
        scraper = InstagramScraper(
            username=args.login,
            password=args.senha,
        )

        with console.status("[bold green]Coletando dados..."):
            posts = scraper.scrape_profile(args.username, max_posts=args.max_posts)

        if not posts:
            console.print("[red]Nenhum post encontrado ou perfil privado.[/red]")
            sys.exit(1)

        summary = scraper.summary(posts)
        print_summary(summary, args.username)

        saved = []
        if args.output in ("csv", "ambos"):
            fname = f"{args.username}_posts.csv"
            scraper.to_csv(posts, fname)
            saved.append(fname)

        if args.output in ("json", "ambos"):
            fname = f"{args.username}_posts.json"
            scraper.to_json(posts, fname)
            saved.append(fname)

        for f in saved:
            console.print(f"[bold green]Salvo:[/bold green] {f}")

    except Exception as e:
        console.print(f"[bold red]Erro:[/bold red] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
