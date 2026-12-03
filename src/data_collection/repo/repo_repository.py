from sqlmodel import Session, select

from src.data_collection.repo.repo import Repo


class RepoRepository:
    @staticmethod
    def save(session: Session, repo: Repo) -> Repo:
        saved_repo = session.merge(repo)
        session.flush()
        return saved_repo

    @staticmethod
    def get_all_repos(session: Session) -> list[Repo]:
        return list(session.exec(select(Repo)).all())

    @staticmethod
    def get_blockchain_repos_ids(session: Session) -> list[int]:
        stmt = select(Repo.id).where(Repo.blockchain.is_not(None))
        return list(session.exec(stmt).all())

    @staticmethod
    def get_non_blockchain_repos_ids(session: Session) -> list[int]:
        stmt = select(Repo.id).where(Repo.blockchain.is_(None))
        return list(session.exec(stmt).all())

    @staticmethod
    def get_owner_login(session: Session, repo_id: int) -> str | None:
        stmt = select(Repo.owner_login).where(Repo.id == repo_id)
        return session.exec(stmt).first()

    @staticmethod
    def get_name(session: Session, repo_id: int) -> str | None:
        stmt = select(Repo.name).where(Repo.id == repo_id)
        return session.exec(stmt).first()

    @staticmethod
    def get_blockchain_repos(session: Session) -> list[Repo]:
        stmt = select(Repo).where(
            Repo.blockchain.is_not(None),
            Repo.blockchain != "",
        )
        return list(session.exec(stmt).all())

    @staticmethod
    def get_non_blockchain_repos(session: Session) -> list[Repo]:
        stmt = select(Repo).where((Repo.blockchain.is_(None)) | (Repo.blockchain == ""))
        return list(session.exec(stmt).all())

    @staticmethod
    def get_repo_by_id(session: Session, repo_id: int) -> Repo | None:
        return session.get(Repo, repo_id)
