import customtkinter as ctk
from ..Theme import theme
from ..utils import color_finder
from ..utilities.image import ImageAsset


class Card(ctk.CTkFrame):
    def __init__(self, parent,
                 text=None,
                 image=None, img_width=500, img_height=300,
                 button_icon=None, button_command=None, icon_size=20, icon_color=theme.icon_norm, skip_recolor=False):
        super().__init__(parent, fg_color="transparent")
        self.parent = parent
        self.parent_color = color_finder(parent)    #? returns a tuple of (light_color, dark_color) based on the parent's fg_color.

        self.img_width : int; self.img_height : int; self.icon_size : int
        _common_vars = ("img_width", "img_height", "icon_size")
        if hasattr(parent, "get_common_kwargs"):
            for var in _common_vars:
                setattr(self, var, parent.get_common_kwargs().get(var, locals().get(var)))

        self.image = ImageAsset(image).resize(self.img_width, self.img_height).photoimage()

        tab_cont = ctk.CTkFrame(self, fg_color="transparent")

        self.canvas = ctk.CTkCanvas(tab_cont, bg=self.parent_color[0] if ctk.get_appearance_mode() == "Light" else self.parent_color[1],
                               bd=0, highlightthickness=0, relief='ridge', width=self.img_width, height=self.img_height)
        self.canvas.pack()
        self.canvas.create_image(0, 0, anchor="nw", image=self.image)

        self.content = ctk.CTkFrame(tab_cont, fg_color=theme.Csec, width=self.canvas.winfo_width())
        self.label_text = ctk.CTkLabel(self.content, text=f"{text}", font=(theme.font, 20), fg_color="transparent", text_color=theme.Ctxt)
        self.label_text.pack(side="left", padx=10, pady=5)
        if button_icon != None:
            self.add_btn(button_icon, button_command, self.icon_size, icon_color, skip_recolor)
        self.content.pack(expand=True, fill="x", pady=(10, 20))

        tab_cont.pack()

        self._post_init()

    def _post_init(self):
        if hasattr(self.parent, "add_widget"):
            self.parent.add_widget(self)

    def add_btn(self, button_icon, button_command, icon_size=None, icon_color=theme.icon_norm, skip_recolor=False):
        if icon_size is None: icon_size = self.icon_size
        button_image = ImageAsset(button_icon).ctkimage(size=(icon_size,icon_size), color=None if skip_recolor else icon_color)
        ctk.CTkButton(self.content, text="", fg_color="transparent", hover_color=theme.Csec, image=button_image,
                        command=button_command, width=icon_size, height=icon_size).pack(side="right", padx=5, pady=5)

    def edit_label(self, text):
        self.label_text.configure(text=text)
