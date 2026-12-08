import argparse
import sys
import warnings
from getpass import GetPassWarning, getpass

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SessionLocal
from app.schemas.user import UserCreate
from app.services.auth import EmailAlreadyRegisteredError, create_admin_user


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Comandos administrativos do Sala Livre.")
    commands = parser.add_subparsers(dest="command", required=True)
    create_admin = commands.add_parser("create-admin", help="Cadastrar um administrador.")
    create_admin.add_argument("--name", required=True)
    create_admin.add_argument("--email", required=True)
    args = parser.parse_args(argv)

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            password = getpass("Senha: ")
            confirmation = getpass("Confirme a senha: ")
    except (GetPassWarning, EOFError, KeyboardInterrupt):
        print("Operação cancelada. Use um terminal com entrada de senha oculta.", file=sys.stderr)
        return 1

    if password != confirmation:
        print("As senhas não coincidem.", file=sys.stderr)
        return 1

    try:
        data = UserCreate(name=args.name, email=args.email, password=password)
    except ValidationError:
        print(
            "Dados inválidos. Confira nome, e-mail e senha (mínimo de 8 caracteres).",
            file=sys.stderr,
        )
        return 1

    try:
        with SessionLocal() as db:
            create_admin_user(db, data)
    except EmailAlreadyRegisteredError:
        print("E-mail já cadastrado. Nenhum usuário existente foi alterado.", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Não foi possível criar o administrador. Confira o banco e as migrations.", file=sys.stderr)
        return 1

    print("Administrador criado com sucesso.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
