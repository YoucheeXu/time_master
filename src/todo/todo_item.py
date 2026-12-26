import tkinter as tk
from tkinter import messagebox
from typing import Unpack, cast

from pygui_simple.winbasic import Container
from pyutilities_simple.logit import po, pv  # pyright: ignore[reportUnusedImport]  # noqa: F401

from src.roundcheckbutton import RoundCheckbutton
from src.todo.todo_type import (
    COLORS,
    FONT_CONFIG,
    SWIPE_CONFIG,
    TodoItemData,
    TodoItemDataAttr,
    TodoItemOptionalData,
)


class TodoItem:
    def __init__(
        self, parent: tk.Frame, tid: int, todo_item_data: TodoItemData, owner: Container, *,
            width: int = 390, show_divider: bool = True) -> None:
        self._parent: tk.Frame = parent
        self._owner: Container = owner
        self._show_divider: bool = show_divider

        self._tid: int = tid
        self._todo_item_data: TodoItemData = todo_item_data

        # Core UI containers
        self._wrapper: tk.Frame = tk.Frame(
            parent, bg=COLORS["background"], height=SWIPE_CONFIG["placeholder_height"], width=width
        )
        self._wrapper.pack(fill="x", pady=0)
        # self._wrapper.todo_id = todo_dict["tid"]

        self._content_frame: tk.Frame = tk.Frame(
            self._wrapper, bg=COLORS["background"], height=SWIPE_CONFIG["placeholder_height"], width=width
        )
        self._content_frame.place(x=0, y=0, relwidth=1.0)

        # State variables
        self._is_delete_btn_visible: bool = False

        self._last_nearest_index: int = -1

        self._edit_mode: bool = False
        self._edit_entry: tk.Entry | None = None
        self._editing: bool = False

        # Create UI components
        self._create_left_area()
        self._create_right_buttons()
        # self._create_delete_button()
        self._create_divider()
        self._bind_events()

        # Text styling
        text_color = COLORS["secondary_text"] \
            if self._todo_item_data["is_completed"] else COLORS["primary_text"]
        strike: str = "overstrike" if self._todo_item_data["is_completed"] else "normal"

        # Main text frame
        self._text_frame: tk.Frame = tk.Frame(self._text_container, bg=COLORS["background"])
        self._text_frame.pack(side="left", fill="both", expand=True, padx=5, pady=2)

        # title
        self._name_label: tk.Label = tk.Label(
            self._text_frame, text=self._todo_item_data["name"],
            font=(FONT_CONFIG["body"][0], FONT_CONFIG["body"][1], "bold", strike),
            bg=COLORS["background"], fg=text_color, anchor="w", wraplength=280, justify="left"
        )
        self._name_label.pack(side="top", fill="x", anchor="w")

        # Note text
        self._note_label: tk.Label = tk.Label(
            self._text_frame, text=self._todo_item_data.get("note", ""),
            font=(FONT_CONFIG["small"][0], FONT_CONFIG["small"][1], strike),
            bg=COLORS["background"], fg=COLORS["secondary_text"], anchor="w", wraplength=280, justify="left"
        )
        if self._todo_item_data.get("note", "").strip():
            self._note_label.pack(side="top", fill="x", anchor="w", pady=(0, 1))
        else:
            self._note_label.pack_forget()

        reminder_color: str = COLORS["danger"] if self._todo_item_data["is_expired"] else COLORS["secondary_text"]

        self._reminder_label: tk.Label = tk.Label(
            self._text_frame, text=self._todo_item_data["reminder_str"],
            font=(FONT_CONFIG["small"][0], FONT_CONFIG["small"][1], strike),
            bg=COLORS["background"], fg=reminder_color, anchor="w", wraplength=280, justify="left"
        )
        self._reminder_label.pack(side="top", fill="x", anchor="w")

        # Bind edit events
        for widget in [self._text_frame, self._name_label, self._note_label, self._reminder_label]:
            _ = widget.bind("<Button-1>", self._on_text_click)
            _ = widget.bind("<B1-Motion>", lambda e: "break")

    @property
    def data(self):
        return self._todo_item_data

    @data.setter
    def data(self, val: TodoItemData):
        self._todo_item_data = val

    def _create_left_area(self) -> None:
        self._left_area: tk.Frame = tk.Frame(
            self._content_frame, bg=COLORS["background"], height=SWIPE_CONFIG["placeholder_height"]
        )
        self._left_area.pack(side="left", fill="both", expand=True)
        _ = self._left_area.pack_propagate(False)

        self._checkbox: RoundCheckbutton = RoundCheckbutton(
            self._left_area, callback=self._on_toggle_completed
        )

        self._text_container: tk.Frame = tk.Frame(self._left_area, bg=COLORS["background"])
        self._text_container.pack(side="left", fill="both", expand=True)

    def _create_right_buttons(self) -> None:
        self._btn_container: tk.Frame = tk.Frame(
            self._content_frame, bg=COLORS["background"], width=80, height=SWIPE_CONFIG["placeholder_height"]
        )
        self._btn_container.pack(side="right", padx=5, pady=0, fill="y")
        _ = self._btn_container.pack_propagate(False)

        # More options button
        self._more_btn: tk.Button = tk.Button(
            self._btn_container, text="⋮", font=("Arial", 14, "bold"), bg=COLORS["background"],
            fg=COLORS["accent"], borderwidth=0, relief="flat", width=2, height=2)
        _ = self._more_btn.configure(command=lambda: self._on_open_detail(self._more_btn.winfo_rootx(),
            self._more_btn.winfo_rooty()))
        self._more_btn.pack_forget()

        # Edit-mode delete button
        self._delete_btn: tk.Button = tk.Button(
            self._btn_container, text="x", font=FONT_CONFIG["small"], bg=COLORS["background"],
            fg=COLORS["danger"], borderwidth=0, width=4)
        _ = self._delete_btn.configure(command=self._on_delete_todo)
        self._delete_btn.pack_forget()

    def _create_divider(self) -> None:
        if self._show_divider:
            self._divider: tk.Frame = tk.Frame(
                self._wrapper, bg=COLORS["border"], height=1, width=400 - 30
            )
            self._divider.place(x=30, y=SWIPE_CONFIG["placeholder_height"]-1)

    def _bind_events(self) -> None:
        # Text edit event
        _ = self._text_container.bind("<Button-1>", self._on_text_click)

    def _on_text_click(self, _: tk.Event) -> str:
        if self._editing:
            return "break"

        self._switch_to_edit_mode()
        return "break"

    def _switch_to_edit_mode(self) -> None:
        if self._editing:
            return

        # Clear text container
        # for widget in self._text_container.winfo_children():
        #     widget.destroy()
        self._text_frame.pack_forget()

        self._editing = True

        # Create edit entry
        original_width: int = int((400 - 100) / 8)
        new_width: int = int(original_width * (2/3))

        self._edit_entry = tk.Entry(
            self._text_container, font=(FONT_CONFIG["body"][0], FONT_CONFIG["body"][1], "bold"),
            bg="white", fg=COLORS["primary_text"], relief="solid", bd=1,
            highlightthickness=1, highlightcolor=COLORS["accent"], width=new_width
        )
        self._edit_entry.pack(side="left", fill="x", expand=False, padx=5, pady=10)
        self._edit_entry.insert(0, self._todo_item_data["name"])
        self._edit_entry.select_range(0, tk.END)
        self._edit_entry.focus_force()

        self._more_btn.pack(side="top", padx=2, pady=0)
        self._delete_btn.pack(side="bottom", padx=2, pady=0)

        # Bind save/cancel
        _ = self._edit_entry.bind("<Return>", lambda e: self.save_edit())
        _ = self._edit_entry.bind("<FocusOut>", lambda e: self.save_edit())
        _ = self._edit_entry.bind("<Escape>", lambda e: self.cancel_edit())

    def save_edit(self) -> None:
        if not self._edit_entry:
            return

        self._editing = False

        self._more_btn.pack_forget()
        self._delete_btn.pack_forget()

        new_text: str = self._edit_entry.get().strip()
        if not new_text:
            new_text = "Unnamed todo"

        self._edit_entry.destroy()
        self._text_frame.pack(side="left", fill="both", expand=True, padx=5, pady=2)

        self.update_text_display(name=new_text)

        _ = self._owner.process_message("ModifyTodo", tid=self._tid, name=new_text)

    def cancel_edit(self) -> None:
        self._editing = False

        self._more_btn.pack_forget()
        self._delete_btn.pack_forget()

        self._text_frame.pack(side="left", fill="both", expand=True, padx=5, pady=2)

    # TODO: complete animation
    def update_text_display(self, **kwargs: Unpack[TodoItemOptionalData]) -> None:
        for attr in TodoItemDataAttr:
            if attr in kwargs:
                new_val = cast(str | bool, kwargs[attr])
                match attr:
                    case "name":
                        assert isinstance(new_val, str)
                        self._todo_item_data["name"] = new_val
                        _ = self._name_label.config(text=new_val)
                    case "note":
                        assert isinstance(new_val, str)
                        self._todo_item_data["note"] = new_val
                        if new_val:
                            _ = self._note_label.config(text=new_val)
                            self._note_label.pack(side="top", fill="x", anchor="w", pady=(0, 1))
                        else:
                            self._note_label.pack_forget()
                    case "reminder_str":
                        assert isinstance(new_val, str)
                        self._todo_item_data["reminder_str"] = new_val
                        _ = self._reminder_label.config(text=new_val)
                    case "is_expired":
                        is_expired = cast(bool, new_val)
                        self._todo_item_data["is_expired"] = is_expired
                        reminder_color: str = COLORS["danger"] if is_expired else COLORS["secondary_text"]
                        _ = self._reminder_label.config(fg=reminder_color)
                    case "is_completed":
                        is_completed = cast(bool, new_val)
                        self._todo_item_data["is_completed"] = is_completed
                        text_color = COLORS["secondary_text"] \
                            if is_completed else COLORS["primary_text"]
                        strike: str = "overstrike" if is_completed else "normal"
                        _ = self._name_label.config(
                            font=(FONT_CONFIG["body"][0], FONT_CONFIG["body"][1], "bold", strike), fg=text_color)
                        _ = self._note_label.config(
                            font=(FONT_CONFIG["small"][0], FONT_CONFIG["small"][1], strike))
                        _ = self._reminder_label.config(
                            font=(FONT_CONFIG["small"][0], FONT_CONFIG["small"][1], strike))
                    case _:
                        raise KeyError(f"There is no {attr} in \
                            #{self._tid} item {self._todo_item_data['name']}")

    def _on_toggle_completed(self) -> None:
        self.cancel_edit()

        self.update_text_display(is_completed=True)

        # Notify to owner
        _ = self._owner.process_message("CompleteTodo", todo=self._todo_item_data)

    def delete(self) -> None:
        # Confirm deletion in edit mode
        if self._edit_mode and not messagebox.askyesno("Confirmation", "Are you sure to delete this todo?"):
            return

        # Notify to owner
        # self._owner.delete_todo_by_id(self._todo_dict["tid"])

    def _on_delete_todo(self):
        if not messagebox.askyesno("Confirmation", "Are you sure to delete this todo?"):
            return

        _ = self._owner.process_message("DeleteTodo", tid=self._tid)

    def _on_open_detail(self, x: int, y: int) -> None:
        if self._editing:
            self.cancel_edit()
        _ = self._owner.process_message("OpenEditTodoDlg",
                mousepos=[x,y], tid=self._tid, owner=self._owner)
        # pv(self._todo_dict)
