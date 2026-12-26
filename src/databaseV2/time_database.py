#!/usr/bin/python3
# -*- coding: UTF-8 -*-
import copy
import datetime
import os
import sqlite3
import uuid
from ast import literal_eval
from collections.abc import Generator
from typing import Unpack, cast

from pyutilities_simple.logit import po, pv
from pyutilities_simple.sqlite import SQLite

from src.action_sys import ActTyp
from src.databaseV2.time_database_reminder import (
    deserialize_reminder_collection,
    serialize_reminder_collection,
)
from src.databaseV2.time_database_type import (
    DayType,
    GeoSql,
    Icon,
    Location,
    Plan,
    PlanAttr,
    PlanData,
    PlanOptionalData,
    PlanSql,
    RecordAttr,
    RecordData,
    RecordSql,
    ReminderAttr,
    ReminderData,
    ReminderOptionalData,
    StatusEnum,
    default_plan_data,
    default_record_data,
    default_reminder_data,
    generate_sqlite_fields,
)


class TimeDatabase:
    """_summary_

    Plans
    | Item | SqlType | PyType | Notes |
    | :--: | :--: | :--: | :--: | :--: | :--: | :--: |
    | pid | int ||  |
    | name | str ||  |
    | note | str ||  |
    | tags | str | list[str] |  |
    | iid | str | tuple[int, int] | id of icon |
    | fid | int ||  |
    | reminders | int ||  |
    | action | int | ActTyp |  |
    | status | int | StatusEnum |  |
    | location | str | LocTuple or None |  |
    | sums | int | in minute |  |
    |  |  |  |  |

    Records
    | Item | SqlType | PyType | Notes |
    | :--: | :--: | :--: | :--: | :--: | :--: | :--: |
    | rid | int ||  |
    | pid | int || refere to pid in Plan |
    | name | str ||  |
    | bgn_dtime | float | datetime.datetime |  |
    | duration | int || in minute |

    Attributes:
        _database (_type_): _description_
        _plan_dict (_type_): _description_
        _plandata_dict (_type_): flatten version of `_plan_dict` with sharing `Plan` with `_plan_dict`
    """
    def __init__(self):
        """_summary_
        """
        self._database: SQLite = SQLite()
        self._plans: dict[int, Plan] = {}
        self._plans_data: dict[int, PlanData] = {}

    def open(self, dbfile: str, req_ver: int = 0) -> tuple[int, str]:
        """_summary_

        Args:
            dbfile (_type_): _description_
        """
        if not os.path.isfile(dbfile):
            ret, str = self._database.open(dbfile,
                detect_types = sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES)
            ver = self._database.read_version()
            if ver != req_ver:
                return -1, (f"Version don't match, require version is "
                    f"{req_ver}, version of database actaully is {ver}")
            if ret == 1:
                self._new(req_ver)
                return 1, f"OK to open {dbfile} and creat table 'Plans' and 'Records'."
        else:
            ret, str = self._database.open(dbfile, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES)
        return ret, str

    def _new(self, ver: int):
        """_summary_
        """
        _ = self._database.execute('''
                PRAGMA foreign_keys = ON
            ''')

        _ = self._database.execute('''
            CREATE TABLE IF NOT EXISTS PLANS(
                pid INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                note TEXT,
                tags TEXT,
                iid TEXT,
                fid INT,
                reminders TEXT,
                action INT,
                status INT,
                location TEXT,
                sums INT
            )''')

        _ = self._database.execute('''
            CREATE TABLE IF NOT EXISTS RECORDS(
                rid INTEGER PRIMARY KEY AUTOINCREMENT,
                pid INT NOT NULL REFERENCES PLANS(pid) ON UPDATE CASCADE,
                name TEXT NOT NULL,
                bgn_dtime REAL,
                duration INT,
                FOREIGN KEY (pid) REFERENCES PLANS(pid) ON DELETE CASCADE
            )''')

        _ = self._database.commit()
        if ver != 0:
            self._database.write_version(ver)

    # TODO: convert geo to location
    def _geo2loc(self, latitude: float, longitude: float):
        """_summary_

        Args:
            latitude (float): _description_
            longitude (float): _description_

        Returns:
            _type_: _description_
        """
        return Location(latitude, longitude)

    def _loc2geo(self, location: Location | None):
        """_summary_

        Args:
            location (LocTuple | None): _description_

        Returns:
            _type_: _description_
        """
        if location is None:
            lat, lng = 0, 0
        else:
            lat, lng = location.lat, location.lng
        return f"({lat}, {lng})"

    def _str2icon(self, iid_str: str):
        if iid_str:
            icon = cast(tuple[int, int], literal_eval(iid_str))
            return Icon(*icon)
        else:
            return None

    def _icon2str(self, icon: Icon | None):
        if icon is not None:
            icon_str= str(tuple(icon))
        else:
            icon_str  = "(0, 0)"
        return icon_str

    def _str2tags(self, tagstr: str) -> list[str]:
        if not tagstr:
            return []
        else:
            return cast(list[str], literal_eval(tagstr))

    def _timestamp2datetime(self, timestamp: float):
        """_summary_

        Args:
            timestamp (float): _description_

        Returns:
            _type_: _description_
        """
        if timestamp > 0:
            return datetime.datetime.fromtimestamp(timestamp)
        else:
            return None

    def _datetime2timestamp(self, dtime: datetime.datetime | None):
        """_summary_

        Args:
            dtime (datetime.datetime | None): _description_

        Returns:
            _type_: _description_
        """
        if dtime is None:
            return -1
        return dtime.timestamp()

    def _str2custom(self, specialstr: str):
        """_summary_

        Args:
            specialstr (str): _description_

        Returns:
            _type_: _description_
        """
        # if specialstr in VALID_DAYTYPE:
        #     return cast(DayType, specialstr)
        # else:
        #     return cast(list[int], literal_eval(specialstr))
        custom = cast(int | list[int], literal_eval(specialstr))
        if isinstance(custom, int):
            return DayType(custom)
        else:
            return custom

    def _get_plan(self, des_pid: int, plans: dict[int, Plan] | None = None):
        if plans is None:
            plans = self._plans
        def get_plan_recursive(des_pid: int, _plans: dict[int, Plan]) -> Plan | None:
            for pid, plan in _plans.items():
                if pid == des_pid:
                    return plan
                if plan.children:
                    if ret := get_plan_recursive(des_pid, plan.children):
                        return ret
            return None
        if plan := get_plan_recursive(des_pid, plans):
            return plan
        else:
            raise KeyError(f"no {des_pid} in self._plan_dict")

    def construct_plan_dict(self):
        for plan in self._plans.values():
            plan.children.clear()
        self._plans.clear()
        for pid, plan_data in self._plans_data.items():
            plan = Plan()
            plan.data = plan_data
            fid = plan_data['fid']
            if fid == -1:
                self._plans[pid] = plan
            else:
                fplan = self._get_plan(fid)
                fplan.children[pid] = plan

    def read_plans(self):
        """ _summary_
        """
        for pid, name, note, tags, iid, fid, reminders_str, action, status, \
            location, sums in cast(Generator[PlanSql],
                self._database.each("SELECT * FROM PLANS")):
            geo = GeoSql(*literal_eval(location))
            locate_at = self._geo2loc(geo.latitude, geo.longitude)
            plan_data: PlanData = {
                "name": name,
                "note": note,
                "tags": self._str2tags(tags),
                "iid": self._str2icon(iid),
                "fid": fid,
                "reminders": deserialize_reminder_collection(reminders_str),
                "action": ActTyp(action),
                "status": StatusEnum(status),
                "location": locate_at,
                "sums": sums
            }
            self._plans_data[pid] = plan_data
        self.construct_plan_dict()

        # pv(self._plan_dict)
        return copy.deepcopy(self._plans_data)

    def read_top_plans(self):
        """ _summary_
        """
        top_plans_data: dict[int, PlanData] = {}
        for pid, name, note, tags, iid, fid, reminders_str, action, status, \
            location, sums in cast(Generator[PlanSql],
                self._database.each("SELECT * FROM PLANS WHERE fid='-1'")):
            geo = GeoSql(*literal_eval(location))
            locate_at = self._geo2loc(geo.latitude, geo.longitude)
            reminders: dict[int, ReminderData] = deserialize_reminder_collection(reminders_str) \
                if reminders_str else {}
            plan_data: PlanData = {
                "name": name,
                "note": note,
                "tags": self._str2tags(tags),
                "iid": self._str2icon(iid),
                "fid": fid,
                "reminders": reminders,
                "action": ActTyp(action),
                "status": StatusEnum(status),
                "location": locate_at,
                "sums": sums
            }
            top_plans_data[pid] = plan_data

        return top_plans_data

    def add_plan(self, **kwargs: Unpack[PlanData]) -> int:
        """_summary_

        Args:
            name (): _description_
            note (): _description_
            tags (): _description_
            iid (): id of icon
            fid (): _description_
            action ( ): _description_
            status (): _description_
            location (): _description_
        Raises:
            RuntimeError: _description_

        Returns:
            int: id of new plan
        """
        plan_data = default_plan_data()
        for key in PlanAttr:
            if key in kwargs:
                plan_data[key] = kwargs[key]

        fid = plan_data["fid"]
        tags = plan_data["tags"]
        tagstr = str(tags)
        icon = plan_data["iid"]
        locstr = self._loc2geo(plan_data["location"])

        plan_sql = PlanSql(-1,
            plan_data["name"],
            plan_data["note"],
            tagstr,
            self._icon2str(icon),
            plan_data["fid"],
            "{}",
            plan_data["action"],
            plan_data["status"],
            locstr,
            plan_data["sums"]
        )

        filtered_fields, field_string, placeholder_string = \
            generate_sqlite_fields(PlanSql, exclude_fields=['pid'])

        sql = f""" INSERT INTO PLANS ({field_string})
            VALUES ({placeholder_string})"""
        po(sql)
        # Convert PlanSqlTuple to dict, then extract filtered fields in order
        plan_dict_sql = plan_sql._asdict()
        param_values = tuple(plan_dict_sql[field] for field in filtered_fields)
        po(param_values)

        _ = self._database.execute1(sql,param_values)
        data = self._database.get(
                "SELECT last_insert_rowid()"
            )
        if data is not None:
            pid = cast(int, data[0])
        else:
            raise RuntimeError("no last_insert_rowid")

        if fid == -1:
            plan = Plan()
            plan.data = plan_data
            self._plans[pid] = plan
        else:
            father_plan = self._get_plan(fid)
            father_plan.children[pid] = Plan()
            father_plan.children[pid].data = plan_data
            
        self._plans_data[pid] = plan_data

        return pid

    def del_plan(self, pid: int):
        """_summary_

        Args:
            pid (int): _description_
        """
        sql = f"DELETE FROM PLANS WHERE pid='{pid}'"
        pv(sql)
        _ = self._database.execute1(sql)

    # TODO: very limit, only two level
    def _modify_plan_fid(self, pid: int, new_fid: int):
        old_fid = -1
        plan = Plan()
        for fid, father in self._plans.items():
            if fid == pid:
                old_fid = father.data["fid"]
                plan = father
                break
            for cid, child in father.children.items():
                if cid == pid:
                    old_fid = child.data["fid"]
                    plan.data = child.data
                    break
        if old_fid == -1:
            if new_fid == -1: # father -> father
                warnmsg = (f"no support father #{pid} plan convert "
                    "to fatherr")
                # raise RuntimeWarning(errmsg)
                po(warnmsg)
                return False, warnmsg
            elif len(plan.children) > 0:   # father with child-> child
                errmsg = (f"no support father #{pid} plan "
                    f"with children degrade to #{new_fid} plan's child")
                po(errmsg)
                return False, errmsg
            elif new_fid == pid:   # father without child-> child
                errmsg = (f"no support father #{pid} plan "
                    f"degrade to itself child")
                po(errmsg)
                return False, errmsg
            else:
                self._plans[new_fid].children[pid].data = plan.data
                del self._plans[pid]
        elif new_fid == -1:    # child -> father
            new_plan = Plan()
            new_plan.data = plan.data
            self._plans[pid] = new_plan
            del self._plans[old_fid].children[pid]
        elif old_fid != new_fid:    # one's child -> another's child
            self._plans[new_fid].children[pid].data = plan.data
            del self._plans[old_fid].children[pid]
        else:   # one's child -> one's child
            warnmsg = (f"no support child #{pid} plan convert "
                "its father to the same father")
            po(warnmsg)
            return False, warnmsg

        plan.data["fid"] = new_fid
        return True, ""

    def modify_plan(self, pid: int, **kwargs: Unpack[PlanOptionalData]):
        """_summary_

        Args:
            pid (int): _description_
            attrib (str): _description_
            newval (_type_): _description_
        """
        plan_data = self._plans_data[pid]
        po(f"Begin to update #{pid} plan '{plan_data["name"]}'")
        attrib_list: list[str] = []
        old_val_list = []
        new_val_sql_list = []
        for key in PlanAttr:
            if key in kwargs:
                attrib = key
                attrib_list.append(attrib)
                old_val_list.append(plan_data[attrib])
                new_val = kwargs[key]
                match attrib:
                    case "name":
                        assert isinstance(new_val, str)
                        plan_data[attrib] = new_val
                        new_val_sql = new_val
                    case "note":
                        assert isinstance(new_val, str)
                        plan_data[attrib] = new_val
                        new_val_sql = new_val
                    case "tags":
                        assert isinstance(new_val, list)
                        tags = cast(list[str], new_val)
                        plan_data[attrib] = tags
                        new_val_sql = str(tags)
                    case "iid":
                        assert isinstance(new_val, Icon) or (new_val is None)
                        icon = new_val
                        plan_data[attrib] = icon
                        new_val_sql = self._icon2str(icon)
                    case "fid":
                        assert isinstance(new_val, int)
                        ret, msg = self._modify_plan_fid(pid, new_val)
                        if not ret:
                            return ret, msg
                        plan_data[attrib] = new_val
                        new_val_sql = new_val
                    case "action":
                        assert isinstance(new_val, ActTyp)
                        plan_data[attrib] = new_val
                        new_val_sql = new_val
                    case "status":
                        assert isinstance(new_val, StatusEnum)
                        plan_data[attrib] = new_val
                        new_val_sql = new_val
                    case "location":
                        assert isinstance(new_val, Location) or (new_val is None)
                        location = new_val
                        plan_data[attrib] = location
                        new_val_sql = self._loc2geo(location)
                    case "sums":
                        assert isinstance(new_val, int)
                        plan_data[attrib] = new_val
                        new_val_sql = new_val
                    case _:
                        raise KeyError(f"There is no {attrib} in Plan {pid}")
                new_val_sql_list.append(new_val_sql)
        set_clause = ", ".join([f"{att}=?" for att in attrib_list])
        sql = f"UPDATE PLANS SET {set_clause} WHERE pid = ?"
        pv(sql)
        params = tuple(new_val_sql_list) + (pid,)
        pv(params)
        _ = self._database.execute1(sql, params)

        po(f"Update {attrib_list} of #{pid} plan '{plan_data["name"]}' " +
            f"from {old_val_list} to {new_val_sql_list}"
        )

        return True

    def get_plan_data(self, pid: int):
        plant_data = self._plans_data[pid]
        return copy.deepcopy(plant_data)

    def get_children(self, pid: int):
        plan = self._get_plan(pid)
        return copy.deepcopy(plan.children)

    def add_reminder(self, pid: int, eid: int | None = None, **kwargs: Unpack[ReminderData]) -> int:
        """_summary_

        Args:
            pid (): _description_
            clk_time ( ): _description_
            bgn_time ( ): _description_
            duration ( ): _description_, in minute
            every (int): _description_, cycle interval
            unit (str): _description_, cycle time unit
            custom ( ): _description_
            cycbgn_dtime ( ): _description_
            cycend_dtime ( ): _description_
        Raises:
            RuntimeError: _description_

        Returns:
            int: id of new reminder
        """
        if eid is None:
            eid = uuid.uuid4().int
        reminder = default_reminder_data()
        for key in ReminderAttr:
            if key in kwargs:
                reminder[key] = kwargs[key]

        reminders = self._plans_data[pid]["reminders"]
        reminders[eid] = reminder

        attr_sql = "reminders"
        newval_sql = serialize_reminder_collection(reminders)
        sql = f"UPDATE PLANS SET {attr_sql} = ? WHERE pid = ?"
        _ = self._database.execute1(sql, (newval_sql, pid))

        po(f"update '{attr_sql}' of #{pid} plan " +
            f"add #{eid} reminder")

        return eid

    def del_reminder(self, pid: int, eid: int):
        """_summary_

        Args:
            eid (int): _description_
        """
        reminders = self._plans_data[pid]["reminders"]
        del reminders[eid]

        attr_sql = "reminders"
        new_val_sql = serialize_reminder_collection(reminders)
        sql = f"UPDATE PLANS SET {attr_sql} = ? WHERE pid = ?"
        _ = self._database.execute1(sql, (new_val_sql, pid))

    def modify_reminder(self, pid: int, eid: int,
            **kwargs: Unpack[ReminderOptionalData]):
        """_summary_

        Args:
            pid (int): _description_
            eid (int): _description_
            attrib (str): _description_
            newval (_type_): _description_
        """
        plan_data = self._plans_data[pid]
        reminders = plan_data["reminders"]
        reminder = reminders[eid]

        po(f"Begin to update '{eid}' reminders of #{pid} plan '{plan_data["name"]}':")
        for key in ReminderAttr:
            if key in kwargs:
                po(f"{key} from '{reminder[key]}' to '{kwargs[key]}'")
                reminder[key] = kwargs[key]

        attr_sql = "reminders"
        new_val_sql = serialize_reminder_collection(reminders)
        sql = f"UPDATE PLANS SET {attr_sql} = ? WHERE pid = ?"
        _ = self._database.execute1(sql, (new_val_sql, pid))

        po("End to update.")

        return copy.deepcopy(reminder)

    # TODO: return copy version
    def get_reminder(self, pid: int, eid: int):
        """_summary_

        Args:
            pi (int): _description_
            eid (int): _description_

        Returns:
            _type_: _description_
        """
        plan_data = self._plans_data[pid]
        reminders = copy.deepcopy(plan_data["reminders"])
        return  reminders[eid]

    def add_record(self, **kwargs: Unpack[RecordData]):
        """ Insert a new record into the RECORDS table

        Args:
            name (str): Name of the record
            bgn_dtime (datetime.datetime): Start datetime of the record
            pid (int, optional): Associated pid, default value is -1
            duration (int, optional): duration of the record in minute, default value is 0

        Returns:
            int: Auto-increment ID (rid) of the newly added record

        Raises:
            RuntimeError: Raised when insertion fails or
                auto-increment ID cannot be obtained
        """
        record = default_record_data()
        for key in RecordAttr:
            if key in kwargs:
                record[key] = kwargs[key]

        record_sql = RecordSql(-1,
            record["pid"],
            record["name"],
            self._datetime2timestamp(record["bgn_dtime"]),
            record["duration"],
        )

        filtered_fields, field_string, placeholder_string = \
            generate_sqlite_fields(RecordSql, exclude_fields=['rid'])

        sql = f""" INSERT INTO RECORDS ({field_string})
            VALUES ({placeholder_string})"""
        po(sql)
        # Convert RecordSqlTuple to dict, then extract filtered fields in order
        record_dict_sql = record_sql._asdict()
        param_values = tuple(record_dict_sql[field] for field in filtered_fields)
        po(param_values)

        _ = self._database.execute1(sql,param_values)
        data = self._database.get(
            "SELECT last_insert_rowid()"
        )
        if data is not None:
            rid = cast(int, data[0])
        else:
            raise RuntimeError("no last_insert_rowid")
        return rid

    def del_record(self, rid: int):
        """Delete a record by rid

        Args:
            rid (int): Record ID to delete (must be positive integer)

        Raises:
            TypeError: If rid is not an integer
            ValueError: If rid is a non-positive integer (invalid for AUTOINCREMENT)
        """
        # Step 1: Validate rid type (enforce int, even in dynamic Python)
        if not isinstance(rid, int):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"rid must be an integer (got {type(rid).__name__}: {rid})")  # pyright: ignore[reportUnreachable]

        # Step 2: Validate rid value (AUTOINCREMENT rid is always positive)
        if rid <= 0:
            raise ValueError(f"rid must be a positive integer (got {rid})")

        # Step 3: Build and execute SQL (keep your original logic)
        sql = f"DELETE FROM RECORDS WHERE rid='{rid}'"
        pv(sql)
        _ = self._database.execute1(sql)

    def get_records(self, start_date: datetime.date, pid: int = -1,
            end_date: datetime.date | None = None):
        """ Query records within the specified date range from the RECORDS table

        Args:
            start_date (datetime.date): Start date of record
            pid (int, optional): Filter records by pid; use -1 to query all pids (default: -1)
            end_date (datetime.date | None): End date of the record,
                defaults to start_date if None (single-day query)

        Returns:
            dict[int, RecordDict]: Dictionary with record ID (rid) as key and record details as value
        """
        records: dict[int, RecordData] = {}
        # Handle default case when end_date is None: query single day
        if end_date is None:
            end_date = start_date

        # Convert dates to ISO format (YYYY-MM-DD) for SQL query
        start_date_iso = start_date.isoformat()
        end_date_iso = end_date.isoformat()
        print(f"Query date range: {start_date_iso} to {end_date_iso}, " +
            f"pid filter: {pid if pid != -1 else 'all'}")

        # Step 1: Dynamically build SQL query and parameters based on pid
        query_parts = [
            "SELECT * FROM RECORDS",
            "WHERE date(bgn_dtime, 'unixepoch', 'localtime') BETWEEN ? AND ?"
        ]
        query_params = [start_date_iso, end_date_iso]

        # Add pid condition if pid != -1 (ignore pid when pid = -1)
        if pid != -1:
            query_parts.append("AND pid = ?")
            query_params.append(str(pid))

        # Combine query parts into final SQL
        query_sql = "\n    ".join(query_parts)

        # Step 2: Iterate over query results and build record dictionary
        for rid, pid_, name, bgn_dtime, duration in \
                cast(Generator[RecordSql],
                self._database.each(query_sql, tuple(query_params))):
            record_data: RecordData = {
                "pid": pid_,
                "name": name,
                "bgn_dtime": self._timestamp2datetime(bgn_dtime),
                "duration": duration
            }
            records[rid] = record_data

        return records

    def get_records_by_pid(self, pid: int):
        """ Query records within the specified date range from the RECORDS table

        Args:
            pid (int): Filter records by pid

        Returns:
            dict[int, RecordDict]: Dictionary with record ID (rid) as key and record details as value
        """
        records: dict[int, RecordData] = {}

        # Step 1: Dynamically build SQL query and parameters based on pid
        query_parts = [
            "SELECT * FROM RECORDS",
            "WHERE pid = ?"
        ]
        query_params = [str(pid)]

        # Combine query parts into final SQL
        query_sql = "\n    ".join(query_parts)

        # Step 2: Iterate over query results and build record dictionary
        for rid, _, name, bgn_dtime, duration in \
                cast(Generator[RecordSql],
                self._database.each(query_sql, tuple(query_params))):
            record_data: RecordData = {
                "pid": pid,
                "name": name,
                "bgn_dtime": self._timestamp2datetime(bgn_dtime),
                "duration": duration
            }
            records[rid] = record_data

        return records

    def close(self):
        """ _summary_

        Returns:
            _type_: _description_
        """
        return self._database.close()
