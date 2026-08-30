from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from .Grid_tile import GridTile

import tkinter as tk
import customtkinter as ctk
from typing import Union, Tuple, Callable, Final
import threading, time
from collections.abc import Iterable
from dataclasses import dataclass, field
from bidict import bidict
from uuid import UUID, uuid4
import os
import inspect

from .Core  import userChest as Chest
from .Theme import theme, change_pixel_color
from .utils import hvr_clr_g
from .Widgets.Scrollable_Frame import ScrollableFrame

@dataclass(eq=False)
class TileConfig:
    row: int
    column: int
    rowspan: int = 1
    columnspan: int = 1
    expandable: bool = True
    width: float = 1
    height: float = 1
    attached_container: Union["GridTile", None] = field(default=None, init=False, repr=False)

    require_config: bool = field(default=False, init=False, repr=False)
    _id: Final[UUID] = field(default_factory=uuid4, init=False, repr=False)

    def __eq__(self, other):
        if not isinstance(other, TileConfig):
            return NotImplemented
        return self._id == other._id

    def __hash__(self):
        return hash(self._id)

    def configure_size(self, page:"Page_BM", width=1, height=1):
        """ to be ran before a layout load/switch"""
        self.require_config = True
        print(f"Configuring size for tile {self._id}: width={width}, height={height}")
        if width != 1 or height != 1:
            self.expandable = False
            self.width = width/Chest.scaleFactor if width != 1 else self.width
            self.height = height/Chest.scaleFactor if height != 1 else self.height
        else:
            self.expandable = True
            self.width, self.height = 1, 1
from .GridLayout import GridLayoutEditor
# from .PackLayout import PackLayoutEditor

class Page_BM(ctk.CTkFrame):
    def __init__(self, layout:dict=None):
        super().__init__(Chest.PageParent, fg_color="transparent")

        self.widget_str = str(self)
        self._name = self.widget_str.split("!")[-1]
        self.openable = True            #? can the page be opened now or not
        self._displayed = False             #? is Page currently opened or not
        self._started = False

        self._grid_editor = GridLayoutEditor(self, *(layout["grid"] if layout else (2, 2, 6)))

        self._current_tiles: bidict["GridTile", str] = bidict()
        self._disconnected_tiles: list[str] = []

        if layout:
            self._current_tiles.update(self._grid_editor.load_layout(layout))
            self._load_tiles()
        else:
            #// self._current_tiles: bidict[ctk.CTkFrame, str] = {}
            self._grid_editor.create_layout(self, list(Chest.Manager.classes_ref["tiles"].keys())) # PackLayoutEditor(self)

    def _generate_relative_import_from_instance(self, instance) -> str:
        """
        instance: an instance of the class you want to create an import statement of
        """
        cls = type(instance)
        symbol_name = cls.__name__

        target_dir = os.path.dirname(os.path.abspath(inspect.getfile(type(self))))
        module_path = os.path.abspath(inspect.getfile(cls))

        rel_path = os.path.relpath(module_path, target_dir)
        rel_path = rel_path[:-3] if rel_path.endswith(".py") else rel_path

        parts = rel_path.split(os.sep)

        up_levels = 0
        while parts and parts[0] == "..":
            up_levels += 1
            parts.pop(0)

        dots = "." * (up_levels + 1)
        module_dotted = ".".join(parts)

        return f"from {dots}{module_dotted} import {symbol_name}"

    def _load_tiles(self, _new=False, _disconnected_tiles=None):
        if _new: self._started = False
        # print(self._current_tiles)    #? Note: self._current_tiles is getting updated from GridLayoutEditor right before this _load_tiles call
        self._disconnected_tiles: list[str] = list(self._current_tiles.values()) if _disconnected_tiles is None else _disconnected_tiles

        for tile_name in self._disconnected_tiles:
            tile_name = tile_name.lower()
            if tile_name not in Chest.Manager.tiles:
                class_name = tile_name.split("-")[0].lower()
                Chest.Manager.tiles[tile_name] = Chest.Manager.classes_ref["tiles"][class_name]()
                Tile_BM.get_tile(tile_name)._name = tile_name

        if _new:
            with open (os.path.abspath(inspect.getfile(type(self))), 'r+') as file:
                data = file.read()
                import_statement = ""
                for tile_name in self._current_tiles.values(): import_statement += "\n"+self._generate_relative_import_from_instance(Tile_BM.get_tile(tile_name))
                data = data.replace("# DESERT_IN: tile_imports", import_statement)
                data = data.replace("layout_state: dict = None", f"layout_state: dict = {self._grid_editor.save_layout()}")
                file.seek(0); file.write(data); file.truncate()
            self.show_page()

    def switch_layout(self, layout:dict):
        #? do a hide check (on tiles that aren't shown on the new layout) before starting the switch
        if not self._tiles_leave_op("layout.switch", set(self._current_tiles.values())-set(layout["tiles"].values())):  #? current_tiles - new_tiles
            return

        for container in self._current_tiles.keys():
            container.grid_forget()
            #? should we hide tiles too?

        new_tiles: dict = self._grid_editor.load_layout(layout, False)
        self._current_tiles.clear(); self._current_tiles.update(new_tiles)
        disconnected_tiles: list[str] = []
        for attached_container, new_tile_name in new_tiles.items():
            if attached_container._displayed_tile is not None: #? old container (already used before - has a tile displayed)
                if new_tile_name == attached_container._displayed_tile: #? want to display the same tile (use the same page)
                    if Tile_BM.get_tile(new_tile_name)._current_page != self: #? if the tile is used by another page before the switch, add it to the disconnected tiles as we don't preserve <the _disconnected_tiles list> between layout switches
                        disconnected_tiles.append(new_tile_name)
                else: #? want to display a different tile (use open_subpage / return_to_source)
                    old_tile = Tile_BM.get_tile(attached_container._displayed_tile)
                    if new_tile_name == old_tile._source_tile[self]:
                        if old_tile._current_page != self: old_tile._process_pack_req(attached_container)  #! Temp solution. i shouldn't need to process a whole tile pack operation just to do a switch to another one
                        old_tile.return_to_source()
                    else:
                        if old_tile._current_page != self: old_tile._process_pack_req(attached_container)  #! Temp solution. i shouldn't need to process a whole tile pack operation just to do a switch to another one
                        old_tile.open_subpage(new_tile_name)
            else: #? new container (use show_page)
                disconnected_tiles.append(new_tile_name)

        self._load_tiles(True, disconnected_tiles)

    def update_width(self):
        for tile_name in self._current_tiles.values():
            Tile_BM.get_tile(tile_name).update_width()
        if self._displayed:
            threading.Thread(target=self._bg_thread_creator, daemon=True).start()

    def show_page(self):
        self._displayed = True
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        for tile_name in self._disconnected_tiles:
            Tile_BM.get_tile(tile_name)._process_pack_req(self._current_tiles.inverse[tile_name])
        self._disconnected_tiles.clear()
        for tile_name in self._current_tiles.values():
            Tile_BM.get_tile(tile_name).lift(aboveThis=self._current_tiles.inverse[tile_name])
            Tile_BM.get_tile(tile_name)._on_show_callbacks()
        if not self._started:
            self._started = True

    def hide_page(self, event) -> bool:
        state = self._tiles_leave_op(event, self._current_tiles.values())
        if state:
            self.place_forget()
            self._displayed = False
        return state

    def _tiles_leave_op(self, event, tiles:Iterable[str]):
        results = [Tile_BM.get_tile(tile_name)._on_leave_check(event) for tile_name in tiles]
        state = all(results)
        if state:
            for tile_name in tiles:
                Tile_BM.get_tile(tile_name)._process_unpack_req()
        return state

    def destroy_page(self):
        return #todo: recheck how this would go properly (a page can be in multiple windows at the same time)
        for tile in self._tiles:
            tile.destroy_page()

    def _bg_thread_creator(self):
        for page in {*Chest.MainPages.values()} - {self}:
            if page._started:
                threading.Thread(target=page._bg_update, daemon=True).start()

    def _bg_update(self):
        openable = self.openable
        self.openable = False
        self.place(relx=0, rely=1, relwidth=1)
        for tile_name in {*self._current_tiles.values()} - {*self._disconnected_tiles}:
            Tile_BM.get_tile(tile_name)._bg_update()
        self.place_forget()
        self.openable = openable

class Tile_BM(ctk.CTkFrame):
    def __init__(self, #page: Page_BM,
                 color:       Tuple[str, str] = hvr_clr_g(theme.Cbg, "ld"),
                 scrollable:  bool = True,
                 start_func:  Callable[[None], None] = lambda: None,
                 pick_func:   Callable[[None], None] = lambda: None,
                 tile_func:   Callable[[Page_BM], None] = lambda page: None,
                 update_func: Callable[[None], None] = lambda: None,
                 leave_func:  Callable[[str], bool] = lambda event: True,
              #* destroy_func:Callable[[None], None] = lambda: None,
                 scrollbar_inside: bool = False,
                 container_pack_side: str = "left",
                 page_pack_side: str = "left",                  #! Propaply not needed anymore (was used with inner scrollbar - with pack)
                 ):
        self.color = color
        self._current_page : Page_BM = None
        self._in_container : "GridTile" = None
        super().__init__(Chest.PageParent, fg_color="transparent")

        self.widget_str = str(self)
        self._name = self.widget_str.split("!")[-1]
        self.scrollable = scrollable
        self.openable = True            #? can the page be opened now or not
        self.opened = False             #? is Page currently opened or not
        self.pickable = False           #? has the page started at least once or not

        self.container_pack_side: str = container_pack_side
        self._is_width_fixed: bool = False
        self.scrollbar_inside:bool = scrollbar_inside

        self._source_tile : dict[Page_BM, str] = {} #? source_tile._name for each page
        self._linked_tiles: list[str] = []              #? linked_tiles._name

        self.starting_call_list = []
        self.picking_call_list = []
        self.updating_call_list = []
        self.leaving_call_list = []
        self.destroying_call_list = []
        self.start_func = start_func
        self.pick_func = pick_func
        self.tile_func = tile_func
        self.update_func = update_func
        self.leave_func = leave_func

        if self.scrollable:
            self.master_frame = ScrollableFrame(self, self, color, scrollbar_inside)
            self.master_frame.pack(fill="both", expand=True)
        else:
            self.master_frame = ctk.CTkFrame(self, fg_color=color, bg_color=theme.Cbg)
            self.master_frame.pack(fill="both", expand=True)

        self.menu_frame = ctk.CTkFrame(Chest.toolsFrame, fg_color="transparent")

        self._queue = []  # list of (name, task)
        self._busy = False
        self._current = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        Chest.Manager.classes_ref["tiles"][cls.__name__.lower()] = cls

    def _update_queue(func):
        def wrapper(self, *args, **kwargs):
            already_queued = any(name == func.__name__ for name, _ in self._queue)
            currently_running = self._current == func.__name__

            if already_queued or currently_running:
                return

            self._queue.append((func.__name__, lambda: func(self, *args, **kwargs)))

            if self._busy:
                return

            self._busy = True
            while self._queue:
                name, task = self._queue.pop(0)
                self._current = name
                task()
            self._busy = False
            self._current = None

        return wrapper

    @_update_queue
    def update_width(self, page_switch=False):
        # print(f"updating width of tile {self.widget_str}. code {self._name} ")
        if self._is_width_fixed and not page_switch:    #? Note: page_switch is always True on first `show_page` call
            return

        if self.pickable:
            self.Updating() # update widgets and user defined functions

        #? temp disabled. to be checked later if we are gonna implement it. see below (_chain_update method)
        # if Tile_BM.get_tile(self._current_page._current_tiles[self._in_container]) == self and self.pickable:
        #     threading.Thread(target=self._chain_thread_creator, daemon=True).start()

    # @_update_queue
    # def update_height(self, event):    #todo: a delay timer needs to be added here, so that if more than one item is being added the function isn't triggered untill all the items are added
    #     """due to vertical placement changes to the content of the frame"""
    #     #? get the height of the contents in the frame
    #     self.update()
    #     self.max_height = self.content_frame.winfo_height()
    #     self.Scrollable_canvas.configure(scrollregion = (0, 0, self.winfo_width(), self.max_height))    # update scroll region

    def get_master(self):
        return self.master_frame

    def Starting(self): # this function is called only once when the page is opened for the first time
        # self.update_width()
        self.pickable = True

        self.menu_frame.place(relx=0.5, rely=0.5, anchor="center")

        for func in self.starting_call_list:
            func()
        self.start_func()

    def Picking(self):
        # print("Picking called for", self._name)
        self.menu_frame.place(relx=0.5, rely=0.5, anchor="center")

        for func in self.picking_call_list:
            func()

        self.pick_func()

    def Updating(self):
        # self.update()     #? Propaply can be removed (due to second update() call in ScrollableFrame._on_resize)
        for func in self.updating_call_list:
            func()

        self.update_func()

    def Leaving(self) -> bool:
        for func in self.leaving_call_list:
            func()

    def add_menu_button(self, icon_path, command, size = (40, 40), pady = 3):
        button_image = change_pixel_color(icon_path, colors=theme.icon_norm)
        button_image = ctk.CTkImage(*button_image, size=size)
        button = ctk.CTkButton(self.menu_frame, text="", fg_color="transparent", hover_color=Chest.Manager.menu_frame._fg_color, image=button_image,
                      command=command, )
        button.pack(pady=pady)
        return button

    def get_scrframe_color(self):
        color = self.get_master()._fg_color
        if color == "transparent":
            return Chest.Manager._fg_color
        else:
            return color


    #^ Show Page
    def _process_pack_req(self, container:ctk.CTkFrame):
        # self.opened = True
        page_change = container.master != self._current_page
        if page_change:
            self._on_page_switch(container)
        self._current_page._current_tiles[self._in_container] = self._name;     self._in_container._displayed_tile = self._name
        self.pack(in_=self._in_container, side=self.container_pack_side, expand=True, fill="both")
        if page_change:
            self.opened = True
            self.update_width(page_change)

    def _on_page_switch(self, container:ctk.CTkFrame):
        if self._current_page is not None:
            if self._in_container in self._current_page._current_tiles and self._current_page._current_tiles[self._in_container] == self._name:
                self._current_page._disconnected_tiles.append(self._name)
            if self._source_tile[self._current_page] is not None:
                Tile_BM.get_tile(self._source_tile[self._current_page])._linked_tiles.remove(self._name)

        self._current_page = container.master
        self._in_container = container
        self._is_width_fixed = container.fixed_width

        if self._current_page not in self._source_tile:
            new_source = Tile_BM.get_tile(self._current_page._current_tiles[container])
            new_source = new_source._name if new_source != self else None
            self._source_tile[self._current_page] = new_source
        if self._source_tile[self._current_page] is not None and self._name not in Tile_BM.get_tile(self._source_tile[self._current_page])._linked_tiles:
            Tile_BM.get_tile(self._source_tile[self._current_page])._linked_tiles.append(self._name)

        # self._current_page._current_tiles[self._in_container] = self._name
        self.tile_func(self._current_page)

    def _on_show_callbacks(self):
        self.opened = True
        if self.pickable:
            self.Picking()
        else:               # means that the page hasn't started yet
            self.Starting()

    def show_page(self, container:ctk.CTkFrame):
        self.lift(aboveThis=container)
        self._process_pack_req(container)
        self._on_show_callbacks()


    #^ Hide Page
    def _on_leave_check(self, event):
        return self.leave_func(event)

    def _process_unpack_req(self) -> bool: #? make sure to perform a _on_leave_check before calling it
        self.Leaving()
        self.opened = False
        self.menu_frame.place_forget()

    def hide_page(self, event) -> bool:
        state = self._on_leave_check(event)
        if state:
            self._process_unpack_req()
            self.pack_forget()
        return state


    def destroy_page(self):
        for func in self.destroying_call_list:
           func()

        self.destroy()
        self.menu_frame.destroy()

    def _bg_update(self):
        openable = self.openable
        self.openable = False
        # self.pack(in_=self._in_container, side=self.container_pack_side, expand=True, fill="both")
        self.update_width()
        # self.pack_forget()
        self.openable = openable

    def open_subpage(self, subpage:Union["Tile_BM", str]):
        if isinstance(subpage, str):
            if subpage.lower() not in Chest.Manager.tiles:
                Chest.Manager.tiles[subpage.lower()] = Chest.Manager.classes_ref["tiles"][subpage.lower()]()
            subpage = Tile_BM.get_tile(subpage)
        if isinstance(subpage, Tile_BM) and (subpage._name not in Chest.Manager.tiles):
            Chest.Manager.tiles[subpage._name] = subpage

        # print(f"from open_subpage: tile {self._name} on page {self._current_page._name}, target is {subpage._name}")    #! << Source of error is that we use the wrong page for this operation
        if subpage.openable and self.hide_page("subpage.enter"):
            current_width = subpage.winfo_width()
            if (not self._in_container.fixed_width) and current_width != 1 and current_width != self._in_container.winfo_width():
                subpage.place(in_=self._in_container, relx=0, rely=1, relwidth=1, relheight=1)
                subpage.update_width()
            subpage.show_page(self._in_container)

    def return_to_source(self):
        # print(f"from return to source: {self._name} on page {self._current_page._name}, source is {self._source_tile[self._current_page]}")       #! << Source of error is that we return from the wrong page
        source = Tile_BM.get_tile(self._source_tile[self._current_page])
        if source is not None and self.hide_page("subpage.leave"):
            current_width = source.winfo_width()
            if (not self._in_container.fixed_width) and current_width != 1 and current_width != self._in_container.winfo_width():
                source.place(in_=self._in_container, relx=0, rely=1, relwidth=1, relheight=1)
                source.update_width()
            source.show_page(self._in_container)
            return

    def reload(self, *args, **kwargs):
        class_name = self.__class__.__name__.lower()
        Chest.Manager.classes_ref["tiles"][class_name] = Chest.Manager.ext_pages_importer(self, reload=True)
        Chest.Manager.tiles[self._name] = Chest.Manager.classes_ref["tiles"][class_name](*args, **kwargs)

        new_instance:"Tile_BM" = Tile_BM.get_tile(self._name)
        new_instance._name = self._name
        new_instance._source_tile  = self._source_tile  #? both `_current_page` and `_in_container` will be set by `on_page_switch`

        is_opened = self.opened
        self.destroy_page()
        if is_opened:
            new_instance.show_page(self._in_container)

    def edit(self):
        print("temp disabled. to be enabled on TileEditor completion"); return
        Chest.Manager.mainpages_dict["Workspace"].edit_tile(self._name)

    @staticmethod
    def get_tile(name: str) -> "Tile_BM":
        return Chest.Manager.tiles.get(name.lower(), None)

    #todo(NOT USED): check if we are gonna have background updates for linked tiles (probably not)
    def _chain_thread_creator(self):
        for tile_name in {*self._linked_tiles, *({self._source_tile[self._current_page]} if self._source_tile[self._current_page] is not None else ())}: #- {Chest.Manager.tiles[self._current_page._current_tiles[self._in_container]]}:
            tile = Tile_BM.get_tile(tile_name)
            if tile.pickable:
                tile._chain_update()

    def _chain_update(self):
        openable = self.openable
        self.openable = False

        self.place(relx=0, rely=1, relwidth=1)
        # for tile in {*self._tiles} - {*self._disconnected_tiles}:
            # tile._bg_update()
        self.update_width()
        self.place_forget()

        self.openable = openable
