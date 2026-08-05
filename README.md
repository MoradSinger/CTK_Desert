![CTk-Desert Cover Image](https://raw.githubusercontent.com/MoradSayed/CTK_Desert/master/src/CTK_Desert/images/Cover_Image.png)
<center><h1>CTk-Desert</h1></center>

**Short Description:** A UI framework designed for rapid prototyping and interactive desktop application development with minimal code, built on top of Tom Schimansky's [CustomTkinter](https://github.com/tomschimansky/customtkinter).  

<!-- [![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/moradsinger) -->

<!-- --- -->

## Table of Contents

1. [Installation](#installation)
2. [Usage](#usage)
3. [License](#license)

> [!WARNING]  
> This framework is currently in the Alpha stage, and may contain bugs or incomplete features.

<!-- --- -->

## Installation

- ### Using pip
   ```console
   pip install CTK_Desert
   ```

<!-- --- -->

## Usage

1. Create an assets folder in the project's directory:

    ```bash
    cd project_dir/
    mkdir Assets  # You can name this folder anything
    ```
2. Script to use:

    ```python
    from CTK_Desert import Desert
    import os

    assets_dir = os.path.join("Assets")
    Desert(assets_dir=assets_dir)
    ```

<!-- --- -->

## License

This project is licensed under the **CC BY-NC 4.0** License - see the [LICENSE](LICENSE) file for more details.

<!-- --- -->

