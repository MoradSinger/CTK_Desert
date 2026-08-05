import customtkinter as ctk
from CTK_Desert.Page_base_model import Tile_BM
from CTK_Desert.Core import userChest as Chest
from CTK_Desert.Theme import theme
from CTK_Desert.utils import hvr_clr_g, color_finder


class DESERT__TILENAME(Tile_BM):
    def __init__(self):
        super().__init__()

        self.frame = self.get_master()
