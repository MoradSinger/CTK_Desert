import customtkinter as ctk
from CTK_Desert.Page_base_model import Page_BM, TileConfig
from CTK_Desert.Core import userChest as Chest
# DESERT_IN: tile_imports


class DESERT__PAGENAME(Page_BM):
    def __init__(self):
        layout_state: dict = None
        super().__init__(layout_state)
