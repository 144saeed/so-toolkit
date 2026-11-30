from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


@dataclass
class CatalogItem:
    key: str
    method: str
    profile: str
    default: bool
    category: str
    desc: str
    raw: dict = field(default_factory=dict)

    def is_installed(self) -> bool:
        from so_manager.installers import get_installer

        installer = get_installer(self.method)
        if not installer:
            return False
        return installer.is_installed(self)


class InstallerPlugin(ABC):
    method: str = ""

    @abstractmethod
    def is_installed(self, item: CatalogItem) -> bool:
        """Return True if the catalog item is currently installed on the system."""

    @abstractmethod
    def install(self, item: CatalogItem) -> None:
        """Install or upgrade the catalog item."""
