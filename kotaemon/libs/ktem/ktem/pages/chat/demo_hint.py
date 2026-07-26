from textwrap import dedent

import gradio as gr
from ktem.app import BasePage


class HintPage(BasePage):
    def __init__(self, app):
        self._app = app
        self.on_building_ui()

    def on_building_ui(self):
        with gr.Accordion(label="提示", open=False):
            gr.Markdown(
                dedent(
                    """
                - 选中聊天回答中的任何文字，可以在右侧面板**高亮相关引用**。
                - **引用出处**可以在 PDF 查看器和原始文本中查看。
                - 你可以在**聊天设置**菜单中调整引用格式和使用高级推理（CoT）。
                - 想**探索更多功能**？前往**帮助**页面创建你的私人空间。
            """  # noqa
                )
            )
