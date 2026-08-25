import customtkinter as ctk
from ..Core import userChest as Chest
from ..Theme import theme
from ..utils import color_finder
from ..utilities.image import ImageAsset


class Stripe(ctk.CTkFrame):
    def __init__(self, parent, # parent is the update frame it`self`. (ex. small_tabs)
                 text,
                 image, img_width=300, img_height=180,
                 button_icon=None, button_command=None, icon_size=25, icon_color=theme.icon_norm, skip_recolor=False):

        super().__init__(parent, fg_color="transparent")#, height=self.image_height)
        self.parent = parent
        self.parent_color = color_finder(parent)    #? returns a tuple of (light_color, dark_color) based on the parent's fg_color.

        self.img_width : int; self.img_height : int; self.icon_size : int
        _common_vars = ("img_width", "img_height", "icon_size")
        if hasattr(parent, "get_common_kwargs"):
            for var in _common_vars:
                setattr(self, var, parent.get_common_kwargs().get(var, locals().get(var)))

        self.image = ImageAsset(image).resize(self.img_width, self.img_height).photoimage()

        canvas = ctk.CTkCanvas(self, bg=self.parent_color[0] if ctk.get_appearance_mode() == "Light" else self.parent_color[1],
                               bd=0, highlightthickness=0, relief='ridge', width=self.img_width, height=self.img_height)
        canvas.pack(side="left")
        canvas.create_image(0, 0, anchor="nw", image=self.image)

        self.tab_title = ctk.CTkLabel(self, fg_color="transparent", text=f"{text}", font=(theme.font, 20), anchor="w", justify="left")
        self.tab_title.pack(padx=20, side="left", fill="x", expand=True)

        if button_icon:
            self.add_btn(button_icon, button_command, self.icon_size, icon_color, skip_recolor)

        self.tab_title.configure(wraplength = self.tab_title.winfo_width()/Chest.scaleFactor)
        self.tab_title.bind('<Configure>', lambda e: self.tab_title.configure(wraplength = self.tab_title.winfo_width()/Chest.scaleFactor))

        self._post_init()

    def _post_init(self):
        if hasattr(self.parent, "add_widget"):
            self.parent.add_widget(self)

    def add_btn(self, button_icon, button_command, icon_size=None, icon_color=theme.icon_norm, skip_recolor=False):
        if icon_size is None: icon_size = self.icon_size
        button_image = ImageAsset(button_icon).ctkimage(size=(icon_size,icon_size), color=None if skip_recolor else icon_color)
        ctk.CTkButton(self, text="", fg_color="transparent", hover_color=self.parent_color, image=button_image,
                      command=button_command, width=icon_size, height=icon_size).pack(side="right")

    def edit_label(self, text):
        self.tab_title.configure(text=text)