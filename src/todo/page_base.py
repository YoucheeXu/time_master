import abc
import tkinter as tk
from tkinter import ttk

from pygui_simple.winbasic import Container
from pyutilities_simple.logit import pv

from src.todo.todo_item import TodoItem
from src.todo.todo_type import TodosDict


class BaseTodoPage(Container, metaclass=abc.ABCMeta):
    """ Base class for all Todo pages (shared UI structure).

    This class provides a reusable UI template for all four todo pages, including
    a title bar with a back button to TodoTab and a content frame for page-specific
    widgets. All concrete pages inherit from this class.

    Args:
        parent: Parent widget (root window or container frame)
        controller: Main application instance for frame navigation
        page_title: Display title for the page's title bar
    """
    def __init__(self, parent: tk.Frame, owner: Container, name: str, page_title: str) -> None:
        self._page_title: str = page_title
        super().__init__(owner)

        self._main_frame: tk.Frame = tk.Frame(parent)

        # -------------------------- Grid Layout (Key to Fill Remaining Space) -------------------------
        # Row 0: Fixed nav/title bar (weight=0)
        # Row 1: Content frame fills ALL remaining space (weight=1)
        # Column 0: Full width fill (weight=1)
        _ = self._main_frame.grid_rowconfigure(0, weight=0)
        _ = self._main_frame.grid_rowconfigure(1, weight=1)
        _ = self._main_frame.grid_columnconfigure(0, weight=1)

        # -------------------------- Title Bar (Consistent for All Pages, Fixed Height) -------------------------
        # Create title bar frame with background color
        nav_bar = tk.Frame(self._main_frame, 
            # bg="#2c3e50",
            height=50)
        # Place title bar in row 0, full width
        nav_bar.grid(row=0, column=0, sticky="nsew", padx=2)
        _ = nav_bar.pack_propagate(False)  # Fix height

        # Back Button (returns to TodoTab)
        back_btn = ttk.Label(
            nav_bar,
            text="<<"
        )
        back_btn.pack(side=tk.LEFT, padx=10, pady=8)
        _ = back_btn.bind("<Button-1>", self._go_back)

        # Page Title Label
        title_label = ttk.Label(
            nav_bar,
            text=self._page_title,
            # fg=COLORS["accent"],
            # bg="white",
            font=("Arial", 14, "bold")
        )
        title_label.pack(side=tk.LEFT, padx=120)

        # Edit button
        # self._edit_btn: ttk.Label = ttk.Label(
        #     nav_bar, text="Edit", font=FONT_CONFIG["small"],
        #     # bg="white",
        #     # fg=COLORS["accent"],
        #     borderwidth=0,
        #     # command=self._toggle_edit_mode
        # )
        # self._edit_btn.place(relx=0.9, rely=0.5, anchor="center")
        # _ = self._edit_btn.bind("<Button-1>", self._toggle_edit_mode)

        # -------------------------- Page Content Frame (FILLS ALL REMAINING SPACE) -----------
        self._content_frame: tk.Frame = tk.Frame(self._main_frame, bg="#ecf0f1")
        self._content_frame.grid(row=1, column=0, sticky="nsew", padx=2, pady=2)

        self._name: str = name
        self._alive: bool = False

        self._todo_items: dict[int, TodoItem] = {}
        self._todos_data: TodosDict = {}

    @property
    def frame(self):
        return self._main_frame

    def _go_back(self, _: object) -> None:
        """ Navigate back to the main TodoTab frame.

        Triggers the main app's frame switching method to display TodoTab.
        """
        assert self._owner is not None
        _ = self._owner.process_message("ShowMainPage")

    @property
    def name(self):
        return self._name

    @property
    def todos(self):
        return self._todos_data

    @todos.setter
    def todos(self, val: TodosDict):
        self._todos_data = val
        pv(self._todos_data)

    def show_page(self):
        self._alive = True
        self.refresh_todos()
        self._main_frame.tkraise()

    def hide_page(self):
        self._alive = False

    @abc.abstractmethod
    def refresh_todos(self):
        pass
