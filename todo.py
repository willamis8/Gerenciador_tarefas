from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean,
    DateTime, ForeignKey
)
from sqlalchemy.orm import sessionmaker, declarative_base, relationship

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt
from rich import box

console = Console()

# ------------------------------
# CONFIGURAÇÃO DO BANCO
# ------------------------------

Base = declarative_base()
engine = create_engine("sqlite:///tarefas.db")
Session = sessionmaker(bind=engine)


# ------------------------------
# MODELOS
# ------------------------------

class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True)
    nome = Column(String, unique=True, nullable=False)

    tarefas = relationship("Tarefa", back_populates="categoria")

    def __repr__(self):
        return f"[{self.id}] {self.nome}"


class Tarefa(Base):
    __tablename__ = "tarefas"

    id = Column(Integer, primary_key=True)
    titulo = Column(String, nullable=False)
    descricao = Column(String)
    prioridade = Column(String)
    concluida = Column(Boolean, default=False)
    data_criacao = Column(DateTime, default=datetime.now)

    data_vencimento = Column(DateTime, nullable=True)

    categoria_id = Column(Integer, ForeignKey("categorias.id"))
    categoria = relationship("Categoria", back_populates="tarefas")

    def atrasada(self):
        if self.data_vencimento and not self.concluida:
            return datetime.now() > self.data_vencimento
        return False


Base.metadata.create_all(engine)


# ------------------------------
# FUNÇÕES
# ------------------------------

def criar_categoria():
    session = Session()
    nome = Prompt.ask("[cyan]Nome da categoria[/cyan]")
    session.add(Categoria(nome=nome))
    session.commit()
    console.print("[green]✔ Categoria criada com sucesso![/green]\n")


def listar_categorias():
    session = Session()
    categorias = session.query(Categoria).all()

    table = Table(title="Categorias", box=box.SIMPLE_HEAVY)
    table.add_column("ID", justify="center")
    table.add_column("Nome")

    for c in categorias:
        table.add_row(str(c.id), c.nome)

    console.print(table)
    console.print("")


def adicionar_tarefa():
    session = Session()

    titulo = Prompt.ask("[cyan]Título[/cyan]")
    descricao = Prompt.ask("[cyan]Descrição[/cyan]")
    prioridade = Prompt.ask("[cyan]Prioridade (baixa/media/alta)[/cyan]", default="baixa")

    console.print("\n[bold]Selecione a categoria:[/bold]")
    listar_categorias()

    categoria_id = int(Prompt.ask("ID da categoria"))

    venc = Prompt.ask("Data de vencimento (YYYY-MM-DD)", default="")
    data_venc = datetime.strptime(venc, "%Y-%m-%d") if venc else None

    tarefa = Tarefa(
        titulo=titulo,
        descricao=descricao,
        prioridade=prioridade.lower(),
        categoria_id=categoria_id,
        data_vencimento=data_venc
    )

    session.add(tarefa)
    session.commit()
    console.print("\n[green]✔ Tarefa adicionada![/green]\n")


def listar_tarefas():
    session = Session()
    tarefas = session.query(Tarefa).all()

    table = Table(
        title="Lista de Tarefas",
        box=box.SIMPLE_HEAVY,
        show_lines=True
    )

    table.add_column("ID", justify="center")
    table.add_column("Título")
    table.add_column("Categoria")
    table.add_column("Status")
    table.add_column("Vencimento")

    for t in tarefas:
        categoria = t.categoria.nome if t.categoria else "Sem categoria"
        status = "✔ concluída" if t.concluida else "✘ pendente"

        if t.atrasada():
            status = "[red]⚠ ATRASADA[/red]"

        table.add_row(
            str(t.id),
            t.titulo,
            categoria,
            status,
            str(t.data_vencimento.date()) if t.data_vencimento else "-"
        )

    console.print(table)
    console.print("")


def concluir_tarefa():
    session = Session()
    tarefa_id = int(Prompt.ask("ID da tarefa a concluir"))

    tarefa = session.query(Tarefa).get(tarefa_id)
    if tarefa:
        tarefa.concluida = True
        session.commit()
        console.print("[green]✔ Tarefa concluída![/green]\n")
    else:
        console.print("[red]Tarefa não encontrada.[/red]")


def excluir_tarefa():
    session = Session()
    tarefa_id = int(Prompt.ask("ID da tarefa a excluir"))

    tarefa = session.query(Tarefa).get(tarefa_id)
    if tarefa:
        session.delete(tarefa)
        session.commit()
        console.print("[yellow]🗑 Tarefa excluída![/yellow]\n")
    else:
        console.print("[red]Tarefa não encontrada.[/red]")


def relatorio_concluidas_periodo():
    session = Session()

    inicio = Prompt.ask("Data inicial (YYYY-MM-DD)")
    fim = Prompt.ask("Data final (YYYY-MM-DD)")

    di = datetime.strptime(inicio, "%Y-%m-%d")
    df = datetime.strptime(fim, "%Y-%m-%d")

    tarefas = (
        session.query(Tarefa)
        .filter(Tarefa.concluida == True)
        .filter(Tarefa.data_criacao >= di)
        .filter(Tarefa.data_criacao <= df)
        .all()
    )

    table = Table(title="Relatório de Concluídas", box=box.SIMPLE_HEAVY)
    table.add_column("ID", justify="center")
    table.add_column("Título")
    table.add_column("Data conclusão")

    for t in tarefas:
        table.add_row(str(t.id), t.titulo, str(t.data_criacao.date()))

    console.print(table)
    console.print("")


# ------------------------------
# MENU
# ------------------------------

def menu():
    while True:
        console.print(Panel.fit(
            "[bold cyan]GERENCIADOR DE TAREFAS[/bold cyan]",
            style="bold white"
        ))

        console.print("""
[1] Criar categoria
[2] Listar categorias
[3] Adicionar tarefa
[4] Listar tarefas
[5] Marcar como concluída
[6] Excluir tarefa
[7] Relatório: concluídas por período
[0] Sair
""")

        opc = Prompt.ask("Escolha uma opção")

        if opc == "1": criar_categoria()
        elif opc == "2": listar_categorias()
        elif opc == "3": adicionar_tarefa()
        elif opc == "4": listar_tarefas()
        elif opc == "5": concluir_tarefa()
        elif opc == "6": excluir_tarefa()
        elif opc == "7": relatorio_concluidas_periodo()
        elif opc == "0":
            console.print("[bold green]Saindo...[/bold green]")
            break
        else:
            console.print("[red]Opção inválida![/red]")


if __name__ == "__main__":
    menu()
