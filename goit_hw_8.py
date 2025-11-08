"""
Модуль для роботи з адресною книгою.

Містить класи:
- Field — базовий клас для полів запису.
- Name — клас для зберігання імені контакту.
- Phone — клас для зберігання номера телефону з перевіркою валідності (10 цифр).
- Birthday — клас для зберігання дня народження (валідація формату DD.MM.YYYY, зберігання як date).
- Record — окремий контакт (ім’я, телефони, опційний день народження).
- AddressBook — колекція записів (успадковує UserDict) з формуванням списку привітань.

Основна функціональність:
- Додавання, пошук і видалення записів у книзі контактів.
- Додавання, редагування, пошук і видалення телефонів у межах одного запису.
- Валідація телефонів (рівно 10 цифр) та дат народження (DD.MM.YYYY).
- Формування списку привітань на наступний тиждень з переносом привітань з вихідних на понеділок.
"""

from __future__ import annotations
from collections import UserDict
from typing import Any, List, Optional, Dict
from datetime import datetime, timedelta, date
import pickle 
from functools import wraps
from colorama import Fore, init
init(autoreset=True)


# Базовий клас для всіх полів (Name, Phone, Birthday тощо)
class Field:
    def __init__(self, value: Any) -> None:
        self.value: Any = value  # Зберігає значення поля (рядок/дата тощо)

    def __str__(self) -> str:
        return str(self.value)


# Клас для зберігання імені контакту
class Name(Field):
    pass


# Клас для зберігання номера телефону з перевіркою валідності (рівно 10 цифр)
class Phone(Field):
    def __init__(self, value: str) -> None:
        if value.isdigit() and len(value) == 10:
            self.value: str = value
        else:
            raise ValueError("Invalid phone number")


# Клас для зберігання дня народження як об'єкта date (валідація DD.MM.YYYY)
class Birthday(Field):
    def __init__(self, value: str) -> None:
        try:
            dt = datetime.strptime(value, "%d.%m.%Y").date()
            self.value = dt
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

    @property
    def date(self) -> date:
        return self.value


# Клас, який представляє один запис (контакт)
class Record:
    def __init__(self, name: str) -> None:
        self.name: Name = Name(name)                 # Ім’я контакту
        # Список телефонів (об’єкти Phone)
        self.phones: List[Phone] = []
        # Місце для дня народження (Birthday або None)
        self.birthday: Optional[Birthday] = None

    # Додає новий телефон у запис (валідується в класі Phone)
    def add_phone(self, phone: str) -> None:
        self.phones.append(Phone(phone))

    # Редагує існуючий номер телефону
    def edit_phone(self, old_phone: str, new_phone: str) -> bool:
        if self.find_phone(old_phone) is None:
            return False
        self.remove_phone(old_phone)
        self.add_phone(new_phone)
        return True

    # Шукає номер телефону серед збережених
    def find_phone(self, phone: str) -> Optional[str]:
        for p in self.phones:
            if p.value == phone:
                return p.value
        return None

    # Видаляє номер телефону
    def remove_phone(self, phone: str) -> Optional[bool]:
        for p in self.phones:
            if p.value == phone:
                self.phones.remove(p)
                return True
        return None

    # Додає день народження (валідація — у класі Birthday)
    def add_bday(self, date_str: str) -> None:
        self.birthday = Birthday(date_str)

    # Текстове представлення запису
    def __str__(self) -> str:
        phones_str = "; ".join(p.value for p in self.phones) or "-"
        bday_str = self.birthday.value.strftime(
            "%d.%m.%Y") if self.birthday else "-"
        return f"Contact name: {self.name.value}, phones: {phones_str}, birthday: {bday_str}"


# Клас адресної книги, що містить усі записи
class AddressBook(UserDict):
    # Додає запис (ключ — ім’я, значення — Record)
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    # Шукає запис за ім’ям
    def find(self, name: str) -> Optional[Record]:
        return self.data.get(name)

    # Видаляє запис за ім’ям
    def delete(self, name: str) -> bool:
        if name in self.data:
            self.data.pop(name)
            return True
        return False

    # Повертає список людей, яких треба привітати протягом наступних 7 днів
    # Формат елементів: {"name": <ім'я>, "congratulation_date": "YYYY.MM.DD"}
    def get_upcoming_birthdays(self) -> List[Dict[str, str]]:
        upcoming_birthdays: List[Dict[str, str]] = []
        today = date.today()
        next_week = today + timedelta(days=7)

        has_birthdays = False  # чи є хоч один контакт із заданим ДН

        for name, record in self.data.items():
            if record.birthday is None:
                continue

            has_birthdays = True

            # дата народження (type: date)
            bday = record.birthday.date
            birthday_this_year = bday.replace(
                year=today.year)   # дата ДН у поточному році

            # Якщо ДН у поточному році вже минув — дивимось наступний рік
            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(
                    year=today.year + 1)

            # Якщо ДН у межах наступних 7 днів — переносимо з вихідних та додаємо до результату
            if today <= birthday_this_year <= next_week:
                if birthday_this_year.weekday() == 5:            # субота
                    birthday_this_year += timedelta(days=2)
                elif birthday_this_year.weekday() == 6:          # неділя
                    birthday_this_year += timedelta(days=1)

                upcoming_birthdays.append({
                    "name": name,
                    "congratulation_date": birthday_this_year.strftime("%Y.%m.%d")
                })

        if not has_birthdays:
            return upcoming_birthdays

        # Для стабільності виводу — відсортуємо за датою
        upcoming_birthdays.sort(key=lambda x: x["congratulation_date"])
        return upcoming_birthdays

# Зберігає об'єкт AddressBook у файл у бінарному форматі (серіалізація через pickle)
def save_data(book, filename="addressbook.pkl"):
    with open(filename, "wb") as f:          # відкриття файлу для запису в бінарному режимі
        pickle.dump(book, f)                 # збереження всього об'єкта book


# Завантажує об'єкт AddressBook із бінарного файлу (десеріалізація через pickle)
def load_data(filename="addressbook.pkl"):
    try:
        with open(filename, "rb") as f:      # відкриття файлу для читання в бінарному режимі
            return pickle.load(f)            # відновлення об'єкта з файлу
    except FileNotFoundError:
        return AddressBook()                 # якщо файл не існує – створюється нова книга


# -----------------
# Консольна частина
HELP_TEXT = """\
Commands:
  hello
      Output: How can I help you?

  add <name> <phone>
      Example: add John 1234567890
      Output: Contact has been added./updated.

  change <name> <old_phone> <new_phone>
      Example: change John 1234567890 0987654321
      Output: Phone updated. або Old phone number has not been found.

  phone <name>
      Example: phone John
      Output: <phones> або Contact is not found.

  all
      Output: All contacts in the form: "<name>: <phones>, birthday: <DD.MM.YYYY|->"
              або "The address book is empty."

  add-birthday <name> <DD.MM.YYYY>
      Example: add-birthday John 17.08.1980
      Output: Birthday has been added./updated.

  show-birthday <name>
      Example: show-birthday John
      Output: <DD.MM.YYYY> або "No birthday is saved."

  birthdays
      Output: List of greetings for the next 7 days (weekend birthdays shifted to Monday),
              або "No birthdays in the next 7 days."

  help
      Display this text.

  close | exit
      Output: Goodbye! and the end of work.
"""


# ------------------------------------------------------------
# Розбираємо введення користувача:
# повертаємо команду (у нижньому регістрі) і список аргументів
def parse_input(user_input):
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args


# -------------------------------------------------------------
# Перехоплюємо типові помилки користувача і повертаємо підказки.
def input_error(func):
    @wraps(func)
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"{Fore.YELLOW}{e.args[0] if e.args else 'Invalid phone number.'}"
        except IndexError as e:
            return f"{Fore.YELLOW}{e.args[0] if e.args else 'Enter contact name.'}"
        except KeyError as e:
            return f"{Fore.YELLOW}{e.args[0] if e.args else 'Contact is not found.'}"
    return inner

# -----------------------------------------------------------------
# Додаємо новий контакт до адресної книжки (або оновлюємо існуючий)


@input_error
def add_contact(args, book: AddressBook):
    if len(args) != 2:
        raise IndexError("Please enter name and phone (10 digits).")

    name, phone, *_ = args
    record = book.find(name)
    message = f"{Fore.GREEN}Contact has been updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = f"{Fore.GREEN}Contact has been added."
    if phone:
        record.add_phone(phone)
    return message

# --------------------------------
# Змінюємо існуючий номер телефону


@input_error
def change_contact(args: list[str], book: AddressBook) -> str:
    if len(args) != 3:
        raise IndexError("Enter: change <name> <old_phone> <new_phone>.")

    name, old_phone, new_phone, *_ = args

    record = book.find(name)
    if record is None:
        raise KeyError("Contact is not found.")

    if not record.edit_phone(old_phone, new_phone):
        return "Old phone number has not been found."

    return f"{Fore.GREEN}Contact has been updated."

# ---------------------------------
# Виводимо номер телефону за іменем


@input_error
def show_phone(args: list[str], book: AddressBook) -> str:
    if len(args) != 1:
        raise IndexError("Enter contact name.")

    name, *_ = args
    record = book.find(name)

    if record is None:
        raise KeyError("Contact is not found.")

    phones = "; ".join(p.value for p in record.phones) or "-"
    return f"{Fore.GREEN}{name}: {phones}"

# -----------------------------------------------------
# Виводимо усі контакти або повідомлення, якщо їх немає


def show_all(book: AddressBook) -> str:
    if not book.data:
        return f"{Fore.RED}The address book is empty."

    lines = []
    for name, record in book.data.items():
        phones = "; ".join(p.value for p in record.phones) or "-"
        birthday = record.birthday.value.strftime(
            "%d.%m.%Y") if record.birthday else "-"
        lines.append(
            f"{Fore.GREEN}{name}{Fore.RESET}: "
            f"{phones}, "
            f"{Fore.GREEN}birthday{Fore.RESET}: {birthday}"
        )

    return "\n".join(lines)

# ------------------------------------------------------------
# Додаємо день народження до AddressBook до існуючого контакту
@input_error
def add_birthday(args: list[str], book: AddressBook) -> str:
    if len(args) != 2:
        raise IndexError("Enter name and birthday in format DD.MM.YYYY.")

    name, bday_str = args
    record = book.find(name)

    if record is None:
        raise KeyError("Contact is not found. Please add the contact first.")

    updated = record.birthday is not None  # чи вже був ДН

    record.add_bday(bday_str)  # валідація відбувається у класі Birthday

    if updated:
        return f"{Fore.GREEN}Birthday has been updated."
    else:
        return f"{Fore.GREEN}Birthday has been added."

# -----------------------
# Виводимо дні народження
@input_error
def show_birthday(args: list[str], book: AddressBook) -> str:
    if len(args) != 1:
        raise IndexError("Enter contact name.")
    name, = args
    record = book.find(name)
    if record is None:
        raise KeyError("Contact is not found.")
    if record.birthday is None:
        return "No birthday is saved."
    return f"{Fore.GREEN}{record.birthday.value.strftime('%d.%m.%Y')}"


# -------------------------------------------
# Виводимо усі контакти, яких треба привітати
@input_error
def birthdays(args: list[str], book: AddressBook) -> str:
    if len(args) != 0:
        raise IndexError("This command takes no arguments.")
    items = book.get_upcoming_birthdays()
    if not items:
        return "No birthdays in the next 7 days."
    lines = [f"{it['name']}: {it['congratulation_date']}" for it in items]
    return "\n".join(lines)


# -----------------------------------------------
# Основна функція — цикл взаємодії з користувачем
def main():
    book = load_data()                       # завантаження книги при старті
    print(f"{Fore.CYAN}Welcome to the assistant bot!")
    print(
        f"Enter '{Fore.MAGENTA}help{Fore.RESET}' to see the list of the commands.")

    while True:
        user_input = input("Enter a command: ").strip()
        if not user_input:
            print(
                f"{Fore.YELLOW}Invalid command. Enter '{Fore.MAGENTA}help{Fore.RESET}' for reference.")
            continue

        command, *args = parse_input(user_input)

        if command in ("close", "exit"):
            save_data(book)                  # ← збереження перед виходом
            print("Goodbye!")
            break
        elif command == "hello":
            print("How can I help you?")
        elif command == "help":
            print(HELP_TEXT)
        elif command == "add":
            print(add_contact(args, book))
        elif command == "change":
            # очікує: name old_phone new_phone
            print(change_contact(args, book))
        elif command == "phone":
            print(show_phone(args, book))      # очікує: name
        elif command == "all":
            print(show_all(book))
        elif command == "add-birthday":
            print(add_birthday(args, book))    # очікує: name DD.MM.YYYY
        elif command == "show-birthday":
            print(show_birthday(args, book))   # очікує: name
        elif command == "birthdays":
            print(birthdays(args, book))       # без аргументів
        else:
            print(
                f"{Fore.YELLOW}Invalid command.{Fore.RESET} Enter '{Fore.MAGENTA}help{Fore.RESET}' for reference.")


# ---------------------------------------------------------------------------
# Виконати main() лише якщо файл запущено напряму, а не імпортовано як модуль
if __name__ == "__main__":
    main()
