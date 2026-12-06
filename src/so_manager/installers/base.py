from abc import ABC, abstractmethod
from dataclasses import dataclass, field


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
    supports_upgrade: bool = False
    required: tuple[str, ...] = ()

    @abstractmethod
    def is_installed(self, item: CatalogItem) -> bool:
        """Return True if the catalog item is currently installed on the system."""

    def is_managed(self, item: CatalogItem) -> bool:
        """Return True if this item is managed by so-toolkit for upgrades."""
        return self.is_installed(item)

    @abstractmethod
    def install(self, item: CatalogItem) -> None:
        """Install or upgrade the catalog item."""

    def uninstall(self, item: CatalogItem) -> None:
        """Uninstall the catalog item if supported."""
        raise NotImplementedError(
            f"Uninstall is not implemented for method '{self.method}'."
        )
