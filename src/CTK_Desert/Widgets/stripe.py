import customtkinter as ctk
from ..Core import userChest as Chest
from ..Theme import theme
from ..utils import color_finder
from ..utilities.image import ImageAsset


class Stripe(ctk.CTkFrame):
    def __init__(self, parent, # parent is the update frame it`self`. (ex. small_tabs)
                 text,
                 image, img_width=300, img_height=180,
                 button_icon=None, button_command=None, icon_size=(25, 25)):

        super().__init__(parent, fg_color="transparent")#, height=self.image_height)

        self.parent_color = color_finder(parent)    #? returns a tuple of (light_color, dark_color) based on the parent's fg_color.

        self.image = ImageAsset(image).resize(img_width, img_height).photoimage()

        canvas = ctk.CTkCanvas(self, bg=self.parent_color[0] if ctk.get_appearance_mode() == "Light" else self.parent_color[1],
                               bd=0, highlightthickness=0, relief='ridge', width=img_width, height=img_height)
        canvas.pack(side="left")
        canvas.create_image(0, 0, anchor="nw", image=self.image)

        tab_title = ctk.CTkLabel(self, fg_color="transparent", text=f"{text}", font=(theme.font, 20), anchor="w", justify="left")
        tab_title.pack(padx=20, side="left", fill="x", expand=True)

        if button_icon:
            button_image = ImageAsset(button_icon).ctkimage(size=icon_size, color=theme.icon_norm)
            ctk.CTkButton(self, text="", fg_color="transparent", hover_color=self.parent_color, image=button_image,
                            command=button_command, width=30, height=30).pack(side="right")

        tab_title.configure(wraplength = tab_title.winfo_width()/Chest.scaleFactor)
        tab_title.bind('<Configure>', lambda e: tab_title.configure(wraplength = tab_title.winfo_width()/Chest.scaleFactor))
