from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from ..Page_base_model import Tile_BM

import customtkinter as ctk
import tkinter as tk

from ..Minimal_scrollbar import Scrollbar
from ..Theme import theme
from ..Core import userChest as Chest
from ..utils import hvr_clr_g


class ScrollableFrame(ctk.CTkFrame):
    REDIRECT = [
    "pack", "pack_configure", "pack_forget",
    "grid", "grid_configure", "grid_remove", "grid_forget",
    "place", "place_configure", "place_forget",
    "lift", "lower"
    ]
    def __init__(self, parent, tile: "Tile_BM", color, scrollbar_inside=True):
        self._tile = tile
        self.current_width = 1

        self.Scrollable_canvas = tk.Canvas(parent, background=color[0] if ctk.get_appearance_mode() == "Light" else color[1],
                                            yscrollincrement=1,
                                            bd=0, highlightthickness=0, relief = 'ridge')
        super().__init__(self.Scrollable_canvas, fg_color=color,
                         background_corner_colors=(theme.Cbg, theme.Cbg, (color), (color)))
        self.Scrollable_canvas.create_window(
            (0,0),
            window=self,
            anchor="nw",
            tags= "frame")

        if scrollbar_inside:
            self.scroll_bar = Scrollbar(self.Scrollable_canvas, tile, color=hvr_clr_g(color, "ld"), side="e",
                                        canvas=self.Scrollable_canvas)
        else:
            self.scroll_bar = Scrollbar(Chest.Manager.scroll_bar_frame, tile, color=color,
                                        auto_hide=False, subpage_style=False,
                                        canvas=self.Scrollable_canvas)
        self.Scrollable_canvas.config(yscrollcommand=self.scroll_bar.set)

        tile.starting_call_list.insert(0, self._on_start)
        tile.updating_call_list.insert(0, self._on_resize)
        if not scrollbar_inside:
            tile.destroying_call_list.append(self.scroll_bar.destroy)

        for name in self.REDIRECT:
            setattr(self, name, getattr(self.Scrollable_canvas, name))


    def _on_start(self):
        self._on_resize()
        self._update_scroll_limit(event=None)
        self.bind("<Configure>", lambda event: self._update_scroll_limit(event))

    def _update_scroll_limit(self, event):
        """due to vertical placement changes to the content of the frame"""
        self.Scrollable_canvas.configure(scrollregion = self.Scrollable_canvas.bbox("all"))

    def _on_resize(self):
        self.update_idletasks()     #? to get proper width value
        event_width = self.Scrollable_canvas.winfo_width()
        if event_width != self.current_width:
            self.Scrollable_canvas.itemconfigure("frame", width=event_width)
            self.current_width = event_width
        self.update_idletasks()     #? to reflect changes to the frame directly, so that any widget inside the frame can be properly resized and placed according to the new width of the frame
