# Eszközkölcsönző

**Hallgató:** Zsebő Gábor
**Monogram:** ZsG

A főablakban eszközöket lehet felvenni, kiadni és visszavenni. Az aktuálisan kiadott eszközök listája külön ablakban nyitható meg. A program az első indításkor hozza létre az üres `devices.db` SQLite-adatbázist a Python-fájlok mellett. Egy eszköz addig van kölcsönben, amíg a hozzá tartozó kiadáshoz nincs visszavétel rögzítve.

## Indítás

A programhoz Python 3 és működő Tkinter kell. A használt modulok a Python standard könyvtárából és a projektből érkeznek. Külön Python-csomag telepítése nem szükséges.

A fejlesztőkörnyezetben a `main.py` fájlt futtasd. Terminálból nyisd meg a program mappáját, majd indítsd a `python3 main.py` paranccsal. Windowson a `py main.py` paranccsal indítható.

### Ha fehér ablak jelenik meg

1. Zárd be a programot. Indítsd el a Tkinter próbaablakát azzal a Pythonnal, amellyel a programot futtattad. A parancs macOS-en és Linuxon `python3 -m tkinter`, Windowson `py -m tkinter`. A próbaablak mutatja a Tcl/Tk verzióját is.
2. Ha a próbaablak is fehér, nem nyílik meg, vagy a konzol régi Tk-verziót jelez, válassz másik Python-telepítést. Macen Tk 8.6 vagy újabb szükséges. Megfelelő Pythont a [python.org macOS telepítőjével](https://www.python.org/downloads/macos/) lehet telepíteni.
3. Ha a próbaablak megjelenik, a `main.py`-t is ugyanazzal a Pythonnal indítsd. PyCharmban a projekt **Python Interpreter** beállításánál válaszd ki. Terminálban használd az új Python futtatható fájlját. Ha már van a projektben egy működő, az új Pythonból létrehozott `.venv`, macOS-en a `./.venv/bin/python3 main.py` paranccsal közvetlenül indíthatod.

## Használat

1. **Felvétel.** Adj meg egy egyedi, szóköz nélküli eszközazonosítót (például `LAP-001`) és egy megnevezést.
2. **Kiadás.** Válassz a raktáron lévő eszközök közül, írd be a kölcsönvevő nevét, majd kattints a **Kiadás** gombra. A program rögzíti az időpontot.
3. **Visszavétel.** Válassz egy kölcsönben lévő eszközt vagy kölcsönvevőt. A gép kiválasztásakor megjelenik a hozzá tartozó név. Ha név alapján választasz és több gép tartozik hozzá, válaszd ki a visszaveendő gépet a szűkített listából. Írd be a visszavevő nevét, majd kattints a **Visszavétel** gombra. A program rögzíti az időpontot, és a kiválasztott eszköz visszakerül a raktári listába.
4. **Kölcsönzési előzmények (utolsó 10).** Az ablak alján az összes eszköz legutóbbi 10 kölcsönzése látszik, a legújabb kiadástól kezdve. A táblázat kisebb ablakban görgethető. Az **Állapot** oszlopban a nyitott kölcsönzéseknél **Kiadva**, a lezárt kölcsönzéseknél **Visszavéve** és a visszavétel időpontja jelenik meg.
5. **Kiadott eszközök.** Az előzmények címsorának jobb szélén található gomb megnyitja az összes még kint lévő eszköz görgethető listáját. Az eszköz, a kölcsönvevő és a kiadás időpontja látszik, a legrégebbi kiadástól a legújabb felé. A lista minden megnyitáskor az adatbázis aktuális állapotát mutatja.

## Modulok és használt függvények

| Modul | Használt elemek és szerepük |
|---|---|
| `tkinter`, `tkinter.ttk` | `Tk()`, `Toplevel()`, `title()`, `mainloop()`, `protocol()`, `destroy()` az ablakok kezeléséhez. A `transient()` a főablakhoz kapcsolja a kiadott eszközök ablakát, a `grab_set()` pedig a bezárásáig oda irányítja a bevitelt. `Frame`, `LabelFrame`, `Label`, `Entry`, `Button`, `Combobox`, `Treeview`, `Scrollbar` a felülethez. `grid()`, `pack()`, `columnconfigure()`, `rowconfigure()` az elrendezéshez. A gombok `command` beállítása és a `bind()` kezeli az eseményeket. `get()`, `set()`, `delete()`, `configure()`, `heading()`, `column()`, `insert()`, `get_children()`, `yview()` a mezők és a táblázatok kezeléséhez. Az `update_idletasks()`, `winfo_screenheight()`, `winfo_reqheight()`, `winfo_reqwidth()` és `geometry()` az ablak magasságát igazítja kisebb kijelzőhöz. |
| `sqlite3` | `connect()`, `executescript()`, `execute()`, `fetchall()`, `close()`. Adatbázis létrehozása, mentés és lekérdezés. |
| `datetime` | `datetime.now()` és `strftime()` a kiadás és a visszavétel helyi időpontjához. |
| `os` | Az `os.path.abspath()`, `os.path.dirname()` és `os.path.join()` az adatbázis útvonalát a program mappájához köti. |
| `sys` | A `sys.platform` alapján a program macOS-en ellenőrzi a Tk verzióját. |
| **`re`** | A bemutatandó modul. `fullmatch()` ellenőrzi, hogy az azonosító egyetlen szóköz nélküli érték-e. `search()` ellenőrzi, hogy a névben van-e a szóközön kívül más karakter. `sub()` egységesíti a névben szereplő szóközöket. |
| `zsg_rental` | Saját modul. A `zsg_validate_name()` saját függvény ellenőrzi és egységesíti a kölcsönvevő és a visszavevő nevét. |

A `re` három függvénye kipróbálható egy belső szóközt tartalmazó azonosítóval (például `LAP 001`), egy üres kölcsönvevőnévvel, majd a `Kiss  Anna` névvel. Az első két esetben a program jelzi a hibát, a harmadikban `Kiss Anna` néven ment.

## Saját osztályok

- `ZsGDatabase` kezeli az adatbázist. Az `add_device()`, `check_out()` és `check_in()` rögzíti a műveleteket. A `list_in_stock()`, `list_on_loan()` és `recent_loans()` adja a három lista tartalmát. A `close()` lezárja az adatbázist.
- `ZsGRentalApp` építi fel az ablakot és kezeli az eseményeket. A `register_device()`, `check_out()`, `check_in()` és `close()` a műveleteket kezeli. Az `on_device_selected()` és az `on_borrower_selected()` összekapcsolja a két legördülőt. A `refresh()` újratölti a főablak listáit és előzményeit. A `show_checked_out_devices()` nyitja meg a kiadott eszközök ablakát, a `create_table()` hozza létre a görgethető táblázatokat.

A `main.py` fájlban a főablak neve `root`, az alkalmazáspéldányé `app`. A grafikus felület a 6. előadás, az automatikus időpont a 7. előadás, az SQLite-kezelés a 8. előadás példáira épül.

Az eszközök és a kölcsönzések ugyanabban az adatbázisban, két táblában vannak. A `JOIN` kapcsolja a kölcsönzéshez az eszköz nevét. Az előzményeknél az `ORDER BY` a legújabb kiadást teszi előre, a `LIMIT` pedig 10 sorra korlátozza a lekérdezést. A kiadott eszközöknél a `WHERE` a nyitott kölcsönzéseket választja ki, az `ORDER BY` pedig a legrégebbivel kezdi a listát. Az SQLite egyedi indexe gondoskodik arról, hogy egy eszközhöz egyszerre csak egy nyitott kölcsönzés tartozhasson.
