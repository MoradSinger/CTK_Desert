import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageColor, ImageTk
import os
import sys
from types import SimpleNamespace
import importlib.util

from .Theme import theme
from .Core import userChest as Chest


class GridTile(ctk.CTkFrame):
    def __init__(self, parent, grid_editor=None):
        super().__init__(parent, width=1, height=1, fg_color=theme.Cbg)    #? width/height are set to 1. because grid can only shrink to the largest frame size only (why we set all frame sizes to 1)
        self.grid_editor = grid_editor
        self.fixed_width: bool = False
        self.fixed_height: bool = False
        self.tile_span: tuple[int, int]

        if grid_editor is not None:
            self.__setup_size_widgets(grid_editor._entry_return_cb)

        self._selected_tile: str = None
        self._displayed_tile: str = None

    @property
    def tile_expandable(self):
        return not (self.fixed_width or self.fixed_height)

    @tile_expandable.setter
    def tile_expandable(self, value):
        if value:
            self.fixed_width: bool = False
            self.fixed_height: bool = False
        else:
            raise ValueError("tile_expandable can only be set to True.\nFor fixed width or height set tile.fixed_width or tile.fixed_height to True.")

    def _get_info(self):
        info = self.grid_info()
        return (int(info["row"]), int(info["column"]),
                int(info["rowspan"]), int(info["columnspan"])) if info else None

    def __setup_size_widgets(self, entry_callback):
        self.widgets_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.state_label = ctk.CTkLabel(self.widgets_frame, fg_color="transparent", text="Expandable", font=(theme.font_B, 20))
        self.width_entry = ctk.CTkEntry(self.widgets_frame, fg_color=theme.Cbg, placeholder_text="width", width=50)
        self.width_entry.bind("<Return>", entry_callback, add="+")
        self.height_entry = ctk.CTkEntry(self.widgets_frame, fg_color=theme.Cbg, placeholder_text="Height", width=50)
        self.height_entry.bind("<Return>", entry_callback, add="+")

    def tile_selector(self, p_names: list[str]):
        self.selector_widget = PageSelector(self, theme.Csec, p_names, self.process_tile_selection)

    def process_tile_selection(self, selected_page):
        #? continue with next tile selection if any
        self.state_label.configure(text=selected_page)
        self._selected_tile = selected_page
        self.grid_editor.picker_display_queue()


class PageSelector(ctk.CTkCanvas):
    FONT_SIZE = 30
    SPACING = FONT_SIZE*1.5

    def __init__(self, parent, color, pages: list[str], callback):
        self.current_color = color[0] if ctk.get_appearance_mode() == "Light" else color[1]
        super().__init__(parent, width=1, height=1,
                         background=self.current_color,
                         bd=0, highlightthickness=0, relief = 'ridge')
        self.pages = pages + ["+ New Tile"]
        self.selected_index = 0
        self.callback = callback
        self.place(relx=0.5, rely=0.5, relwidth=1, relheight=0.8, anchor="center")

        #? create page names
        self.setup_names()

        #? fading effect
        fade_path = os.path.join(os.path.abspath(os.path.join(Chest.Manager.original_icons_dir, os.pardir)), "Fade.png")
        self.fade_original = Image.open(fade_path).convert("RGBA")
        self.fade_colored = self.setup_fade(self.fade_original, self.current_color)
        self.fade_id :int = None

        #? updating positions and sizes
        self.update_idletasks()
        width = self.winfo_width(); height = self.winfo_height()
        self._resize_configuration(SimpleNamespace(width=width, height=height))
        self.moveto("page_name", x=self.FONT_SIZE/2)

        #? binds
        self.bind("<Configure>", self._resize_configuration)
        self.bind("<MouseWheel>", self._on_mousewheel)
        self.bind("<Button-1>", self._on_click)

    @property
    def selected_page(self):
        return self.pages[self.selected_index]

    def setup_names(self):
        for i, page_name in enumerate(self.pages):
            self.create_text(-500, self.FONT_SIZE + i * self.SPACING, text=page_name, anchor="w",
                             font=(theme.font_B, self.FONT_SIZE), tags=(page_name, "page_name"),
                             fill=theme.Ctxt[0] if ctk.get_appearance_mode() == "Light" else theme.Ctxt[1])

    def setup_fade(self, img, color):
        alpha = img.getchannel("A")
        colored = Image.new("RGBA", img.size, (*ImageColor.getrgb(color), 255))
        colored.putalpha(alpha)

        return colored

    def _resize_configuration(self, event):
        self._update_names_position(event.height)
        self._update_fade_size(event)

    def _update_names_position(self, height):
        _,y1,_,y2 = self.bbox(self.selected_page)
        self.move("page_name", 0, height/2 - (y1+y2)/2)

    def _update_fade_size(self, event):
        self.fade_overlay = ImageTk.PhotoImage(self.fade_colored.resize((event.width, event.height), Image.Resampling.LANCZOS))
        if self.fade_id: self.itemconfig("fade_overlay", image=self.fade_overlay)
        else: self.fade_id = self.create_image(0, 0, image=self.fade_overlay, anchor="nw", tags="fade_overlay")

    def _on_mousewheel(self, event):
        if event.delta > 0:
            self.selected_index = max(min((self.selected_index - 1), len(self.pages)-1), 0)
        else:
            self.selected_index = max(min((self.selected_index + 1), len(self.pages)-1), 0)
        self._update_names_position(self.winfo_height())

    def _on_click(self, event):
        x, y = event.x, event.y
        clicked_items = self.find_overlapping(0, y, x, y)[0]    #? index 0 because names are always created first
        target_tags = self.gettags(clicked_items)
        if target_tags[1] == "page_name":
            target_item = target_tags[0]
            index = self.pages.index(target_item)

            if index != self.selected_index:
                #? in this case we scroll to the clicked item
                print(f"Scroll to: {target_item}")
                self.selected_index = index
                self._update_names_position(self.winfo_height())
            else:
                if self.selected_index == len(self.pages)-1:
                    x1, y1, x2, y2 = self.bbox(self.pages[self.selected_index])
                    self.tile_name_entry = ctk.CTkEntry(self, border_width=0, fg_color=self.current_color,
                                                        placeholder_text="Tile Name", font=(theme.font_B, self.FONT_SIZE))
                    ENTRY_height = self.SPACING
                    ENTRY_internal_left_padding = 6*Chest.scaleFactor
                    self.create_window(x1-ENTRY_internal_left_padding, (y1+(y1+ENTRY_height))/2, window=self.tile_name_entry,
                                       anchor="w", tags="tile_name_entry",
                                       width=self.winfo_width()*0.95, height=ENTRY_height)
                    self.tile_name_entry.after_idle(self.tile_name_entry.focus_set)
                    self.tile_name_entry.bind("<Return>", self._on_entry_return, add="+")
                    return
                #? in this case we select the clicked item
                self._send_name(self.pages[self.selected_index])

    def _on_entry_return(self, event):
        name = self.tile_name_entry.get()
        if not (name == ""):                #todo: name validation
            #? create new tile file from template with selected name.
            path = self._create_tile_file(name)
            if path:
                self._import_tile_file(name, path)
            else:
                self.tile_name_entry.delete(0, "end")
                return
            self._send_name(self.tile_name_entry.get())

    def _send_name(self, target:str):
        # print(f"selected page: {target}, new: {new}")
        #? unbind all events, then unplace/destroy the selector.
        self.unbind("<Configure>")
        self.unbind("<MouseWheel>")
        self.unbind("<Button-1>")
        self.place_forget()
        #? call a method with the selected page.
        self.callback(target)

    def _create_tile_file(self, tile_name):
        with open (os.path.join(os.path.dirname(__file__), "Tile_EX_Code.py"), 'r') as file:    # open the example code file
            data = file.read()

        data = data.replace("DESERT__TILENAME", tile_name)
        # data = data.replace(r'"DESERT__SCROLLABLE"', str(self.scrollableCBVar.get()))

        path = tk.filedialog.askdirectory(title="Select a directory to save the new tile file", initialdir=Chest.userPagesDirectory)
        if path:
            with open (os.path.join(path, f"{tile_name}.py"), 'w') as file:              # create a new file with the page name
                file.write(data)

            return path
        return None

    def _import_tile_file(self, tile_name, path):
        spec = importlib.util.spec_from_file_location(tile_name, os.path.join(path, f"{tile_name}.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[tile_name] = module
        spec.loader.exec_module(module)
