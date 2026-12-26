"""向后兼容：CosmosBackground → GalaxyBackgroundWidget。"""

from app.ui.galaxy_background import GalaxyBackgroundWidget

CosmosBackground = GalaxyBackgroundWidget

__all__ = ["CosmosBackground", "GalaxyBackgroundWidget"]
