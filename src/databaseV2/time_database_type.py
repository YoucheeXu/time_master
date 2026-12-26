#!/usr/bin/python3
# -*- coding: UTF-8 -*-
import datetime
import re
from dataclasses import dataclass, field
from enum import IntEnum, auto
from typing import NamedTuple, TypedDict, TypeVar

from src.action_sys import ActTyp


class TimeUnit(IntEnum):
    HOUR = auto()
    DAY = auto()
    WEEK = auto()
    MONTH = auto()
    SEASON = auto()
    YEAR = auto()


class DayType(IntEnum):
    EVERYDAY = auto()
    WORKDAY = auto()
    WEEKEND = auto()
    HOLIDAY = auto()

DAYTYPE_NAMES = {dt.name for dt in DayType}


T = TypeVar('T', bound=IntEnum)
def str_to_intenum[T: IntEnum](enum_cls: type[T], name_str: str) -> T:
    """
    Convert an exact-matching string to the corresponding IntEnum instance (name-based).
    Returns None if the string is not a valid IntEnum name (avoids KeyError).

    Args:
        enum_cls: Target IntEnum class (e.g., StatusEnum, ActTyp)
        name_str: String matching the IntEnum's NAME (e.g., "ONGOING", "NOACTION")

    Returns:
        Corresponding IntEnum instance, or None if invalid name
    """
    # __members__ = {name: IntEnumInstance, ...} → direct name lookup
    normalized_str = name_str.strip().upper()
    return enum_cls.__members__[normalized_str]


class GeoSql(NamedTuple):
    """_summary_

    Attributes:
        latitude (): latitude
        longitude (): longitude
    """
    latitude: float
    longitude: float


class PlanSql(NamedTuple):
    """ _summary_

    Attributes:
        pid (int): _description_
        name (): _description_
        note (): _description_
        tags (): _description_
        iid (): id of icon
        fid (): _description_
        reminders (): _description_
        action ( ): _description_
        status (): _description_
        location (): _description_
        sums (): _description_, in minute
    """
    pid: int
    name: str
    note: str
    tags: str
    iid: str
    fid: int
    reminders: str
    action: int
    status: int
    location: str
    sums: int


class StatusEnum(IntEnum):
    DELETED = -1
    ONGOING = 0
    COMPLETED = 1       # or archived


class Location(NamedTuple):
    """ _summary_

    Attributes:
        lat (): latitude
        lng (): longitude
        name (): _description_
        city (): _description_
        address (str | str): _description_
        altitude (float): _description_, default to 0
    """
    lat: float
    lng: float
    name: str = ""
    city: str = ""
    address: str | None = None
    altitude: float = 0.0


class Icon(NamedTuple):
    """ _summary_

    Attributes:
        grp_idx (): index of group
        ele_idx (): index of element
    """
    grp_idx: int
    ele_idx: int


class ReminderData(TypedDict):
    """ _summary_

    Attributes:
        clk_time ( ): _description_
        bgn_time ( ): _description_
        duration ( ): _description_, in minute
        every (int): _description_
        unit (TimeUnit): _description_
        custom ( ): _description_
        cycbgn_dtime ( ): _description_
        cycend_dtime ( ): _description_
    """
    clk_time: datetime.time | None
    bgn_time: datetime.time | None
    duration: int
    every: int
    unit: TimeUnit
    custom: DayType | list[int]
    cycbgn_dtime: datetime.datetime | None
    cycend_dtime: datetime.datetime | None


class ReminderOptionalData(TypedDict, total=False):
    clk_time: datetime.time | None
    bgn_time: datetime.time | None
    duration: int
    every: int
    unit: TimeUnit
    custom: DayType | list[int]
    cycbgn_dtime: datetime.datetime | None
    cycend_dtime: datetime.datetime | None

ReminderAttr = list(ReminderData.__annotations__.keys())


def default_reminder_data() -> ReminderData:
    return {
        "clk_time": None,
        "bgn_time": None,
        "duration": 0,
        "every": 0,
        "unit": TimeUnit.WEEK,
        "custom": DayType.EVERYDAY,
        "cycbgn_dtime": None,
        "cycend_dtime": None
    }


class ReminderDataV2(TypedDict):
    """ _summary_

    Examples:
        >>> last Satuday of every month = {
            "every": 1,
            "unit": TimeUnit.MONTH,
            "day": DayType.EVERYDAY,
            "day_custom": [],
            "week_custom": [6],
            "month_custom": [-1],
            "season_custom": [],
            "year_custom": [],
        }

        >>> first day of every month = {
            "every": 1,
            "unit": TimeUnit.MONTH,
            "day": DayType.EVERYDAY,
            "day_custom": [1],
            "week_custom": [],
            "month_custom": [],
            "season_custom": [],
            "year_custom": [],
        }

        >>> first workday of every month = {
            "every": 1,
            "unit": TimeUnit.MONTH,
            "day": DayType.WORKDAY,
            "day_custom": [1],
            "week_custom": [],
            "month_custom": [],
            "season_custom": [],
            "year_custom": [],
        }

        >>> every day = {
            "every": 1,
            "unit": TimeUnit.DAY,
            "day": DayType.EVERYDAY,
            "day_custom": [],
            "week_custom": [],
            "month_custom": [],
            "season_custom": [],
            "year_custom": [],
        }

    Attributes:
        clk_dtime ( ): _description_
        bgn_dtime ( ): _description_
        duration ( ): _description_, in minute
        every (int): _description_
        unit (TimeUnit): _description_
        day_type (): _description_
        day_custom ( ): _description_
        week_custom ( ): _description_
        month_custom ( ): _description_
        season_custom ( ): _description_
        year_custom ( ): _description_
        end_dtime ( ): _description_
    """
    clk_dtime: datetime.datetime | None         # ?
    bgn_dtime: datetime.datetime | None
    duration: int
    every: int
    unit: TimeUnit
    day_type: DayType
    day_custom: list[int]                       # day 1~365
    week_custom: list[int]                      # day 1~7
    month_custom: list[int]                     # week 1~4
    season_custom: list[int]                    # month 1~3
    year_custom: list[int]                      # season 1~4
    end_dtime: datetime.datetime | None


# Weekday number to name mapping (1=Monday, 7=Sunday - conforms to common conventions)
WEEKDAY_MAPPING = {
    1: "Monday",
    2: "Tuesday",
    3: "Wednesday",
    4: "Thursday",
    5: "Friday",
    6: "Saturday",
    7: "Sunday"
}
# Reverse mapping for parsing (name → number)
WEEKDAY_NAME_TO_NUM = {v.lower(): k for k, v in WEEKDAY_MAPPING.items()}


# TODO: very limit
# FIXME: Every week in clk_str
def reminder2str(reminder: ReminderData) -> tuple[str, str]:
    """ Convert ReminderDataDict to a human-readable natural language description string

    Args:
        reminder: Dictionary conforming to ReminderDict type

    Returns:
        Natural language clock string (e.g., "Workday 21:00", "Monday of every 4 weeks 21:00")
        Natural language schedule string (e.g., "Workday 15m", "Monday of every 4 weeks 15m")

    Raises:
        ValueError: Raised when field values are invalid (e.g., every < 1, weekday numbers outside 1-7)
        TypeError: Raised when custom field has unsupported type (not str/List[int])
    """
    # 1. Extract and validate base fields
    clk_time = reminder["clk_time"]

    if clk_time is None:
        time_text = ""
    else:
        # 3. Process time text (format as HH:MM, e.g., 21:00)
        time_text = clk_time.strftime("%H:%M")

    duration = reminder["duration"]
    every = reminder["every"]
    if every < 0:
        raise ValueError(f"Value of 'every' must be >= 0, current value: {every}")
    elif every == 0:
        return time_text, f"{duration}m"

    unit = reminder["unit"]
    custom = reminder["custom"]

    # 2. Process frequency text (optimize singular/plural: no 's' for every=1, add 's' for every>1)
    unit_text = unit.name.lower()
    if every == 1:
        frequency_text = f"Every {unit_text}"
    else:
        frequency_text = f"Every {every} {unit_text}s"

    # 4. Process custom field by scenario to generate core description
    if unit == TimeUnit.HOUR:
        clk_str = f"{frequency_text} {time_text}" if time_text else ""
        schedule_str = f"{frequency_text} {duration}m"
    else:
        if isinstance(custom, DayType):
            # Scenario 1: custom is DayType (ED/WD/HD)
            custom_text = custom.name.capitalize()
            # Simplify description (omit frequency when every=1, e.g., "Work day 21:00")
            if every == 1:
                clk_str = f"{custom_text} {time_text}" if time_text else ""
                schedule_str = f"{custom_text} {duration}m"
            else:
                clk_str = f"{custom_text} of {frequency_text} {time_text}" if time_text else ""
                schedule_str = f"{custom_text} of {frequency_text} {duration}m"

        else:
            # Scenario 2: custom is list of weekday numbers (e.g., [1,3])
            if unit == TimeUnit.WEEK:
                # Validate number validity in list
                invalid_days = [day for day in custom if day not in WEEKDAY_MAPPING]
                if invalid_days:
                    raise ValueError(f"Weekday numbers must be between 1-7, invalid values: {invalid_days}")
                # Convert to weekday names (use comma separator for multiple days, e.g., "Monday, Wednesday")
                custom_names = [WEEKDAY_MAPPING[day] for day in custom]
            custom_names = [str(num) for num in custom]
            custom_text = ", ".join(custom_names)
            if custom_text:
                # Combine description (e.g., "Monday of every 4 weeks 21:00")
                clk_str = f"{custom_text} of {frequency_text} {time_text}" if time_text else ""
                schedule_str = f"{custom_text} of {frequency_text} {duration}m"
            else:
                clk_str = f"{frequency_text} {time_text}" if time_text else ""
                schedule_str = f"{frequency_text} {duration}m"

    return clk_str, schedule_str

def parse_duration(text: str) -> int:
    """Parse duration string into integer minutes.

    Args:
        text: Duration substring (e.g., "everyday 15m", "everyday 30m", "everyweek 1h", "everyweek 1h30m")

    Returns:
        Integer duration in minutes

    Raises:
        ValueError: If duration format is invalid
    """
    if not text:
        return 0
    _DURATION_RE = re.compile(r"(?:(\d+)h)?(?:(\d+)m)", re.IGNORECASE)
    match = _DURATION_RE.search(text.strip())
    if not match or not (match.group(1) or match.group(2)):
        raise ValueError(f"Invalid duration format '{text}' (expected every* Xm, every* Xh, every* XhYm)")
    h = int(match.group(1)) if match.group(1) else 0
    m = int(match.group(2)) if match.group(2) else 0
    return h * 60 + m

def time2str(time: datetime.time | None):
    """ convert datetime.time to string "%H:%M"

    Args:
        time (datetime.time | None): _description_

    Returns:
        _type_: _description_
    """
    if time is None:
        return ""
    return datetime.time.strftime(time, "%H:%M")


def str2time(time_str: str):
    """ convert string "%H:%M" to datetime.time

    Args:
        time_str (str): _description_

    Returns:
        _type_: _description_
    """
    if time_str:
        return datetime.datetime.strptime(time_str, "%H:%M").time()
    else:
        return None


def date2str(date: datetime.date | None):
    if date is None:
        return ""
    return date.strftime("%Y-%m-%d %A")

def str2date(date_str: str):
    if date_str:
        return datetime.datetime.strptime(date_str, "%Y-%m-%d %A").date()
    return None


class PlanData(TypedDict):
    """ _summary_

    Attributes:
        name (): _description_
        note (): _description_
        tags (): _description_
        iid (): id of icon
        fid (): _description_
        reminders ( ): _description_
        action ( ): _description_
        status (): _description_
        location (): _description_
        sums (): _description_, in minute
    """
    name: str
    note: str
    tags: list[str]
    iid: Icon | None
    fid: int
    reminders: dict[int, ReminderData]
    action: ActTyp
    status: StatusEnum
    location: Location | None
    sums: int


class PlanOptionalData(TypedDict, total=False):
    name: str
    note: str
    tags: list[str]
    iid: Icon | None
    fid: int
    reminders: dict[int, ReminderData]
    action: ActTyp
    status: StatusEnum
    location: Location | None
    sums: int

PlanAttr = list(PlanData.__annotations__.keys())

def default_plan_data() -> PlanData:
    """ Independent factory function to return default PlanDataDict values.
    Replaces the inline lambda for better maintainability and testability.

    Returns:
        PlanDataDict: Default data structure for Plan.data field
    """
    return {
        "name": "",
        "note": "",
        "tags": [],
        "iid": None,
        "fid": -1,
        "reminders": {},
        "action": ActTyp.NOACTION,
        "status": StatusEnum.ONGOING,
        "location": None,
        "sums": 0
    }

@dataclass
class Plan:
    """ Data class representing a plan with core data and child plans.

    Attributes:
        data (PlanDataDict): Core plan metadata (name, status, reminders, etc.)
        children (dict[int, Plan]): Nested child plans (key = child ID, value = child plan data)
    """
    data: PlanData = field(default_factory=default_plan_data)
    children: dict[int, "Plan"] = field(default_factory=dict)

class PlanDataV2(TypedDict):
    """ _summary_

    Attributes:
        name (): _description_
        note (): _description_
        tags (): _description_
        order (): _description_
        iid (): id of icon
        fid (): _description_
        reminders ( ): _description_
        action ( ): _description_
        status (): _description_
        location (): _description_
        sums (): _description_, in minute
    """
    name: str
    note: str
    tags: list[str]
    order: int
    iid: Icon | None
    fid: int
    reminders: dict[int, ReminderData]
    action: ActTyp
    status: StatusEnum
    location: Location | None
    sums: int


class RecordSql(NamedTuple):
    """_summary_

    Attributes:
        rid (int): _description_
        pid (int): _description_
        name (str): _description_
        bgn_dtime (): _description_
        duration (): _description_, in minute
    """
    rid: int
    pid: int
    name: str
    bgn_dtime: float
    duration: int


class RecordData(TypedDict):
    """ _summary_

    Attributes:
        pid (int): _description_
        name (str): _description_
        bgn_dtime (): _description_
        duration (): _description_, in minute
    """
    pid: int
    name: str
    bgn_dtime: datetime.datetime | None
    duration: int

RecordAttr = list(RecordData.__annotations__.keys())

def default_record_data() ->RecordData:
    return {
        "pid": -1,
        "name": "",
        "bgn_dtime": None,
        "duration": 0,
    }


def generate_sqlite_fields(tuple_class: type[NamedTuple],
        exclude_fields: list[str] | None = None):
    """ Generate safe field names, placeholder string, and field string for SQL.

    Returns:
        tuple: (filtered_fields list, field_string "name, note...", placeholder_string "?, ?...")
    """
    # all fields
    all_fields = list(tuple_class._fields)
    # Validate excluded fields (prevent typos)
    if exclude_fields is not None:
        invalid_fields = [f for f in exclude_fields if f not in all_fields]
        if invalid_fields:
            raise ValueError(f"Invalid excluded fields: {invalid_fields}")

        # Filter fields (remove excluded ones)
        filtered_fields = [f for f in all_fields if f not in exclude_fields]
    else:

        filtered_fields = all_fields

    # Generate safe strings (field names = static, no injection risk)
    field_string = ", ".join(filtered_fields)  # e.g., "name, note, tags..."
    placeholder_string = ", ".join(["?"] * len(filtered_fields))  # e.g., "?, ?, ?..."

    return filtered_fields, field_string, placeholder_string
