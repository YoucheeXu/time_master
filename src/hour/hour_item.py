import tkinter as tk
from typing import cast

from pygui_simple.tkwin.imagebuttonctrl import ImageButtonCtrl
from pygui_simple.tkwin.labelctrl import LabelCtrl
from pygui_simple.tkwin.tkcontrols import ImagePanelCtrl
from pygui_simple.winbasic import Widget, WinBasic, on_message

from src.database.time_database_type import (
    IconTuple,
    PlanDataDict,
    ReminderDataDict,
    reminder2str,
)


class HourItem(WinBasic):
    def __init__(self, parent: Widget, hid: int, name: str, iid: IconTuple,
            reminders: dict[int, ReminderDataDict], sums: int, fid: int, owner: WinBasic) -> None:
        """ _summary_

        Args:
            parent (): _description_
            hid (int): _description_
            name (str): _description_
            iid (IconTuple): _description_
            reminders (): _description_
            sums (int): _description_, in minutes
            fid (int, optional): _description_
        """
        # self._owner: WinBasic = owner
        super().__init__(owner.path, "", owner)

        self._hid: int = hid
        self._reminders: dict[int, ReminderDataDict] = reminders
        self._fid: int = fid

        self._app: WinBasic = owner

        image_path = cast(str, owner.process_message("getImagePath", group=iid.grpidx, index=iid.eleidx))

        frm_main = parent
        is_subitem = (fid != -1)
        if is_subitem:
            frm_group = self._app.get_control(f"frmGroup{fid}")
            item_padx1 = 15
            item_padx2 = 5
        else:
            xml = self._app.create_xml("Frame", {"id":f"frmGroup{hid}"})
                 # "options":"{'borderwidth':1,'relief':'ridge'}"})
            _, frm_group = self._app.create_control(frm_main, xml, 2)
            item_padx1 = 0
            item_padx2 = 5

        level = 3
        frmitem_xml = self.create_xml("Frame", {"id": f"frmItem{hid}"})
        _, frm_item = self.create_control(frm_group, frmitem_xml, level)

        level = 4

        radio = 0.8 if is_subitem else 1.0

        btnitem_xml = self.create_xml("ImageButton", {"id": "btnItemHour",
            "image": image_path,
            "options": f"{{'height': {int(60 * radio)}, 'width': {int(60 * radio)}}}"}, frmitem_xml)
        _, btn_item = self.create_control(frm_item, btnitem_xml, level)
        self.assemble_control(btn_item, {"layout":"grid",
            "grid":"{'row':0,'column':0,'rowspan':2}"}, '  '*level)

        lblitem_xml = self.create_xml("Label", {"text": name,
            "id": f"lblItem{hid}", "options": "{'width':48}"}, frmitem_xml)
        _, lbl_item = self.create_control(frm_item, lblitem_xml, level)
        self.assemble_control(lbl_item, {"layout":"grid",
            "grid":"{'row':0,'column':1,'sticky':'w'}"},
            f"{'  '*level}")

        frmclock_xml = self.create_xml("Frame", {"id": f"frmClock{hid}"}, frmitem_xml)
        _, frm_clock = self.create_control(frm_item, frmclock_xml, level)
        self.assemble_control(frm_clock, {"layout":"grid",
            "grid": "{'row':1,'column':1,'sticky':'w'}"}, f"{'  '*level}")

        pnlclock_xml = self.create_xml("ImagePanel", {"id": f"pnlClock{hid}",
            "image": "resources\\VaadinAlarm.png",
             "options": "{'height':20, 'width':20}"}, frmclock_xml)
        _, pnl_clock = self.create_control(frm_clock, pnlclock_xml, level)
        self.assemble_control(pnl_clock, {"layout":"pack",
            "pack":"{'side':'left'}"}, f"{'  '*level}")

        i = 0
        for eid, data in reminders.items():
            clk_str, _ = reminder2str(data)
            if clk_str:
                lblclock_xml = self.create_xml("Label", {"id": f"lblClock{hid}_{eid}",
                    "text": clk_str,
                    "options":"{'justify':'center'}"}, frmclock_xml)
                _, lbl_clock = self.create_control(frm_clock, lblclock_xml, level)
                lbl_clock.watch_event("<Button-1>", "ModifyClock", eid=eid)
                self.assemble_control(lbl_clock, {"layout":"pack",
                    "pack":"{'side':'left'}"}, f"{'  '*level}")
                i += 1

        if i <= 0:
            cast(ImagePanelCtrl, pnl_clock).hide()

        lblsum_xml = self.create_xml("Label", {"id": "lblSumHour",
            "text": f"{sums/60:.1f}\nhours", "clickable": "true",
            "options":"{'justify':'center'}"}, frmitem_xml)
        _, lbl_sum = self.create_control(frm_item, lblsum_xml, level)
        self.assemble_control(lbl_sum, {"layout":"grid",
            "grid":"{'row':0,'column':2,'rowspan':2,'sticky':'w'}"}, f"{'  '*level}")

        self.assemble_control(frm_item, {"layout": "pack",
            "pack": f"{{'side':'top','pady':1,'padx':({item_padx1},{item_padx2})}}"},
            f"{'  '*(level-1)}")

        if not is_subitem:
            if hid == 1:
                pady1 = 10
            else:
                pady1 = 5
            self.assemble_control(frm_group, {"layout": "pack",
                "pack":f"{{'side':'top','pady':({pady1},5),'fill':'x'}}"}, f"{'  '*(2-1)}")

    def update_attrib(self, attrib: str, val: str | int, eid: int = 0):
        """ _summary_

        Args:
            attrib (str): _description_
            val (str | float): _description_

        Raises:
            KeyError: _description_
        """
        match attrib:
            case "name":
                ctrl_item1 = cast(LabelCtrl, self.get_control(f"lblItem{self._hid}"))
                _ = ctrl_item1.configure(text=val, anchor='w')
            case "image":
                ctrl_item2 = cast(ImageButtonCtrl, self.get_control("btnItemHour"))
                ctrl_item2.change_image(cast(str, val))
            case "clock":   # lblClock{hid}_{eid}
                if val in ["", "选择定时提醒"]:
                    return
                ctrl_item3 = cast(LabelCtrl, self.get_control(f"lblClock{self._hid}_{eid}"))
                ctrl_item3.set_text(cast(str, val))
            case "sum":
                ctrl_item4 = cast(LabelCtrl, self.get_control("lblSumHour"))
                _ = ctrl_item4.configure(text=f"{float(val)/60:.1f}\nhours")
            case _:
                raise KeyError(f"Unkonw arrtrib: {attrib}")

    def get_attrib(self, attrib: str, eid: int = 0) -> str:
        """ _summary_

        Args:
            attrib (str): _description_

        Returns:
            str: _description_
        """
        val: str = ""
        match attrib:
            case "name":
                ctrl_item1 = cast(LabelCtrl, self.get_control(f"lblItem{self._hid}"))
                val = cast(str, ctrl_item1['text'])
            # case "image":
                # ctrl_item2 = cast(ImageButtonCtrl, self.get_control("btnItemHour")
                # raise NotImplementedError("")
            case "clock":
                ctrl_item3 = cast(LabelCtrl, self.get_control(f"lblClock{self._hid}_{eid}"))
                val = ctrl_item3.get_text()
            case "sum":
                ctrl_item4 = cast(LabelCtrl, self.get_control("lblSumHour"))
                val = cast(str, ctrl_item4['text'])
            case _:
                val = ""
        return val

    def delete(self):
        """ _summary_

        """
        self.delete_control(f"frmItem{self._hid}")
        self.delete_control("btnItemHour")
        self.delete_control(f"lblItem{self._hid}")
        self.delete_control(f"pnlClock{self._hid}")

        plan = cast(PlanDataDict, self._app.process_message("GetHourDetail", hid=self._hid))
        for eid in plan["reminders"]:
            self.delete_control(f"lblClock{self._hid}_{eid}")
        self.delete_control("lblSumHour")
        self.delete_control(f"frmClock{self._hid}")
        if self._fid == -1:
            self._app.delete_control(f"frmGroup{self._hid}")

    def add_clock_ctrl(self, eid: int, reminder: ReminderDataDict):
        clk_str, _ = reminder2str(reminder)

        level = 4

        pnl_clock = cast(ImagePanelCtrl, self.get_control(f"pnlClock{self._hid}"))
        if not pnl_clock.visible:
            pnl_clock.show()

        frm_clock = self.get_control(f"frmClock{self._hid}")

        lblclock_xml = self.create_xml("Label", {"id": f"lblClock{self._hid}_{eid}",
            "text": clk_str, "clickable": "true",
            "options":"{'justify':'center'}"})
        _, lbl_clock = self.create_control(frm_clock, lblclock_xml, level, self)
        self.assemble_control(lbl_clock, {"layout":"pack",
            "pack":"{'side':'left'}"}, f"{'  '*level}")
        lbl_clock.watch_event("<Button-1>", "ModifyClock", eid=eid)

    @on_message("btnItemHour")
    def on_open_detail_dialog(self, **_0: object):
        _ = self.owner.process_message("ShowPage", page="Detail", hid=self._hid)

        return True

    @on_message("lblSumHour")
    def on_open_record_dialog(self, **kwargs: object):
        detail = cast(PlanDataDict,
            self.owner.process_message("GetHourDetail", hid=self._hid))
        _ = self.owner.process_message("ShowRecordHourDialog",
            owner=self, mousepos=kwargs["mousepos"], hid=self._hid, detail=detail)

        return True

    @on_message("ModifyClock")
    def on_modify_clock(self, **kwargs: object):
        eid = cast(int, kwargs["eid"])
        id_ctrl = cast(str, kwargs["id"])
        lbl_clock = cast(LabelCtrl, self.get_control(id_ctrl))
        old_clock_str = lbl_clock.get_text()
        event = cast(tk.Event, kwargs["event"])
        mousepos = event.x_root, event. y_root
        reminder = self._reminders[eid]
        new_reminder = cast(ReminderDataDict,
            self.owner.process_message("ShowSelClockDlg",
                owner=self, mousepos=mousepos, reminder=reminder))
        clock_str, _ = reminder2str(new_reminder)
        if clock_str != old_clock_str:
            clock_time = new_reminder["clk_time"]
            # self.modify_clock(self._hid, eid, clock_time, cast(DayType, reminder["custom"]))
            _ = self.owner.process_message("ModifyClock",
                hid=self._hid, eid=eid, clk_time=clock_time, custom=reminder["custom"])

        return True
