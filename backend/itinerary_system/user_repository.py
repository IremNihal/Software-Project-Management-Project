"""User account storage for TECH-03."""

from dataclasses import dataclass

from .models import User, Role
from .authentication import hash_password, verify_password


@dataclass(frozen=True)
class UserAccount:
    """A user and their securely hashed password."""

    user: User
    username: str
    password_hash: str


class UserRepository:
    """In-memory storage of user accounts."""

    def __init__(self) -> None:
        self._accounts: dict[str, UserAccount] = {}

    def create_user(
        self,
        user_id: str,
        username: str,
        name: str,
        password: str,
        role: Role,
    ) -> User:
        username = username.strip().lower()

        if not username or not user_id.strip() or not password:
            raise ValueError("Account fields must not be empty.")

        if username in self._accounts:
            raise ValueError("Username already exists.")

        if self.get_by_id(user_id) is not None:
            raise ValueError("User ID already exists.")

        user = User(id=user_id, name=name, role=role)

        self._accounts[username] = UserAccount(
            user=user,
            username=username,
            password_hash=hash_password(password),
        )

        return user

    def authenticate(
        self, username: str, password: str
    ) -> User | None:
        account = self._accounts.get(username.strip().lower())

        if account is None:
            return None

        if not verify_password(password, account.password_hash):
            return None

        return account.user

    def get_by_id(self, user_id: str) -> User | None:
        for account in self._accounts.values():
            if account.user.id == user_id:
                return account.user

        return None