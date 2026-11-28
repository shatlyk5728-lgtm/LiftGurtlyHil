import csv
import json
import os
import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

APP_NAME = "LiftGurtlyHil"
APP_VERSION = "2.5.4"
BRANDS = ("Otis", "KONE", "Schindler")
REFERENCE_BRANDS = ("TKE / ThyssenKrupp", "Mitsubishi Electric", "Fujitec", "Hitachi", "Toshiba", "Hyundai", "Sigma", "Orona", "Monarch", "Xizi", "SJEC", "Wittur")
FIELDS = ("name", "description", "possible_causes", "check_steps", "urgency", "safety_note", "source_note")
COLUMNS = ("manufacturer", "model", "code") + FIELDS

TEXT = {
 "ru": {
  "subtitle":"СПРАВОЧНИК КОДОВ ОШИБОК ЛИФТОВ", "manufacturer":"Производитель", "all_brands":"Все производители",
  "model":"Модель", "all_models":"Все модели", "search":"Поиск по коду или описанию…", "search_title":"Поиск",
  "results":"Найденные ошибки", "details":"Карточка ошибки", "import":"Импорт", "export":"Экспорт",
  "template":"Шаблон CSV", "favorites":"★ Избранное", "history":"История поиска", "empty":"Выберите код ошибки слева.",
  "no_data":"Пока нет записей. Импортируйте проверенную базу CSV или JSON.",
  "manufacturer_l":"Производитель", "model_l":"Модель", "code":"Код ошибки", "name":"Название",
  "description":"Описание", "possible_causes":"Возможные причины", "check_steps":"Шаги проверки",
  "urgency":"Срочность", "safety_note":"Предупреждение", "source_note":"Источник",
  "language":"Язык", "count":"Записей в справочнике", "shown":"Показано", "all":"Все",
  "import_ok":"Импортировано / обновлено записей: ", "export_ok":"Файл успешно сохранён.",
  "template_ok":"Шаблон CSV сохранён.", "required":"Обязательные поля: manufacturer, model, code.",
  "bad_file":"Неподдерживаемый формат или неверная структура файла.", "favorite_added":"Добавлено в избранное",
  "favorite_removed":"Удалено из избранного", "close":"Закрыть", "empty_fav":"В избранном пока ничего нет.",
  "empty_hist":"История поиска пуста.", "safety":"СПРАВОЧНАЯ ИНФОРМАЦИЯ. Не заменяет официальную документацию производителя. Диагностику и любые работы с лифтом выполняет только обученный и допущенный специалист.",
  "source_required":"У записи должен быть указан источник для проверки."
 },
 "tk": {
  "subtitle":"LIFT ÝALŇYŞ KODLARY BOÝUNÇA MAGLUMAT KITAPÇASY", "manufacturer":"Öndüriji", "all_brands":"Ähli öndürijiler",
  "model":"Model", "all_models":"Ähli modeller", "search":"Kod ýa-da düşündiriş boýunça gözleg…", "search_title":"Gözleg",
  "results":"Tapylan ýalňyşlyklar", "details":"Ýalňyşlyk maglumatlary", "import":"Import", "export":"Eksport",
  "template":"CSV nusgasy", "favorites":"★ Saýlananlar", "history":"Gözleg taryhy", "empty":"Çep tarapdan ýalňyşlyk koduny saýlaň.",
  "no_data":"Entäk ýazgy ýok. Barlanan CSV ýa-da JSON maglumatlar binýadyny import ediň.",
  "manufacturer_l":"Öndüriji", "model_l":"Model", "code":"Ýalňyşlyk kody", "name":"Ady",
  "description":"Düşündiriş", "possible_causes":"Mümkin sebäpler", "check_steps":"Barlag ädimleri",
  "urgency":"Gyssaglylyk", "safety_note":"Howpsuzlyk duýduryşy", "source_note":"Çeşme",
  "language":"Dil", "count":"Binýaddaky ýazgylar", "shown":"Görkezilýär", "all":"Ählisi",
  "import_ok":"Import edilen / täzelenen ýazgylar: ", "export_ok":"Faýl üstünlikli saklandy.",
  "template_ok":"CSV nusgasy saklandy.", "required":"Hökmany meýdanlar: manufacturer, model, code.",
  "bad_file":"Faýlyň görnüşi goldanylmaýar ýa-da gurluşy nädogry.", "favorite_added":"Saýlananlara goşuldy",
  "favorite_removed":"Saýlananlardan aýryldy", "close":"Ýap", "empty_fav":"Saýlananlarda entäk ýazgy ýok.",
  "empty_hist":"Gözleg taryhy boş.", "safety":"MAGLUMAT ÜÇIN. Öndürijiniň resmi resminamalarynyň ornuny tutmaýar. Lift bilen bagly anyklaýyş we ähli işler diňe ýörite taýýarlykly, ygtyýarly hünärmen tarapyndan ýerine ýetirilmelidir.",
  "source_required":"Ýazgyda barlamak üçin çeşme görkezilmelidir."
 }
}

def data_dir():
    p = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p

DB_PATH = data_dir() / "liftgurtlyhil.db"

def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS manufacturers(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
    CREATE TABLE IF NOT EXISTS models(id INTEGER PRIMARY KEY, manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id), name TEXT NOT NULL, UNIQUE(manufacturer_id,name));
    CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY, model_id INTEGER NOT NULL REFERENCES models(id), code TEXT NOT NULL, name TEXT DEFAULT '', description TEXT DEFAULT '', possible_causes TEXT DEFAULT '', check_steps TEXT DEFAULT '', urgency TEXT DEFAULT '', safety_note TEXT DEFAULT '', source_note TEXT DEFAULT '', UNIQUE(model_id,code));
    CREATE TABLE IF NOT EXISTS favorites(error_id INTEGER PRIMARY KEY REFERENCES errors(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS search_history(id INTEGER PRIMARY KEY, query TEXT NOT NULL, searched_at TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    for brand in BRANDS + REFERENCE_BRANDS:
        db.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)", (brand,))
    # Verified starter entries transcribed from the cited controller manuals.
    # Bilingual explanations are stored together so the offline app can show both languages.
    starter = [
      ("TKE / ThyssenKrupp", "ICON32 controller", "1018", "Normal limit error / Ýokarky-aşaky çäk ýalňyşlygy",
       "RU: Одновременно активны верхний и нижний нормальные концевые входы. Возможные причины по руководству: помехи/неверная нагрузка CAN-шины автомобиля, проблема магнита селектора или неисправный модуль ввода-вывода.\nTK: Ýokarky we aşaky adaty çäk girişleri bir wagtda işjeň. Gollanmada görkezilen mümkin sebäpler: awtoulagyň CAN ulgamynda päsgelçilik/nädogry ýük, selektoryň magnit meselesi ýa-da I/O modulyň näsazlygy.",
       "RU: Точное состояние входов и CAN должен проверять квалифицированный специалист по сервисному руководству ICON32.\nTK: Girişleriň we CAN ulgamynyň ýagdaýyny diňe ICON32 hyzmat gollanmasy boýunça ygtyýarly hünärmen barlamalydyr.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34, апрель 2020. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1019", "Position / limit disagreement / Ýerleşiş bilen çäkleriň gabat gelmezligi",
       "RU: Положение кабины не согласуется с нормальными концевыми входами; селектор при этом не потерян, кабина не находится на верхнем или нижнем этаже. Возможные причины: CAN-помехи или магнит селектора.\nTK: Kabinanyň ýagdaýy adaty çäk girişleri bilen gabat gelmeýär; selektor ýitirilmedik, kabina ýokarky ýa-da aşaky gatda däl. Mümkin sebäpler: CAN päsgelçiligi ýa-da selektoryň magniti.",
       "RU: Сверить сигналы положения и входы только по сервисной процедуре контроллера.\nTK: Ýerleşiş signallaryny we girişleri diňe kontrolýoryň hyzmat tertibi boýunça deňeşdirmeli.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1020", "I/O database software error / I/O maglumatlar bazasynyň programma ýalňyşlygy",
       "RU: Повреждена база данных входов/выходов I/O либо изменена контрольная сумма.\nTK: I/O giriş-çykyş maglumatlar binýady zaýalanan ýa-da gözegçilik jemi üýtgän.",
       "RU: Требуется диагностика конфигурации и ПО контроллера по документации производителя.\nTK: Öndürijiniň resminamalary boýunça kontrolýoryň konfigurasiýasyny we programma üpjünçiligini anyklamak gerek.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1021", "Safety node / I/O state error / Howpsuzlyk düwüni ýa-da I/O ýagdaý ýalňyşlygy",
       "RU: Узел безопасности недоступен либо комбинация сигналов I/O недопустима. В руководстве среди причин указаны ошибка проводки или неисправность I/O.\nTK: Howpsuzlyk düwüni elýeterli däl ýa-da I/O signallarynyň utgaşmasy rugsat berilmeýär. Gollanmada sim birikmesiniň ýalňyşlygy ýa-da I/O näsazlygy mümkin sebäp hökmünde görkezilýär.",
       "RU: Проверка цепей безопасности и входов — только специалистом с допуском.\nTK: Howpsuzlyk zynjyrlaryny we girişleri diňe ygtyýarly hünärmen barlamalydyr.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1022", "Run monitor timeout / Hereket wagtynyň çäkden geçmegi",
       "RU: Истекло время контроля движения; руководство указывает слишком длительное движение на скорости точного доведения как возможную причину.\nTK: Herekete gözegçilik wagty gutardy; gollanmada takyk deňleýiş tizliginde aşa uzak hereket etmek mümkin sebäp hökmünde görkezilýär.",
       "RU: Не пытайтесь перезапускать лифт самостоятельно; требуется проверка журнала и параметров специалистом.\nTK: Lifti özbaşdak täzeden işe girizmäň; hünärmen hadysalar ýazgysyny we parametrleri barlamalydyr.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1023", "Wrong direction run / Nädogry ugurda hereket",
       "RU: Контроллер выдал команду движения в одну сторону, но фактическое направление оказалось противоположным.\nTK: Kontrolýor bir ugra hereket buýrugyny berdi, emma hakyky hereket ters ugurda boldy.",
       "RU: Потенциально опасная неисправность. Вывести лифт из эксплуатации и вызвать сервисную организацию.\nTK: Bu howply näsazlyk bolup biler. Lifti ulanmakdan aýyryp, hyzmat gullugyny çagyryň.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1024", "Excessive re-levels / Gaýtadan deňlemegiň aşa köp bolmagy",
       "RU: Более 25 повторных доведений за 5 минут. В руководстве возможными причинами названы неисправный или неправильно отрегулированный клапан.\nTK: 5 minudyň içinde 25-den köp gaýtadan deňleme. Gollanmada näsaz ýa-da nädogry sazlanan klapan mümkin sebäp hökmünde görkezilýär.",
       "RU: Не регулировать клапаны самостоятельно; требуется осмотр специалиста.\nTK: Klapanlary özbaşdak sazlamaň; hünärmen barlagy zerur.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1029", "LU and LD active together / LU we LD bir wagtda işjeň",
       "RU: Одновременно активны входы выравнивания вверх (LU) и вниз (LD).\nTK: Ýokary (LU) we aşak (LD) deňleýiş girişleri bir wagtda işjeň.",
       "RU: Требуется диагностика датчиков, проводки и входов по документации ICON32.\nTK: ICON32 resminamalary boýunça datçikleri, simleri we girişleri anyklamak gerek.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1040", "Door closing watchdog failure / Gapynyň ýapylmagyna gözegçilik ýalňyşlygy",
       "RU: В ожидаемый интервал не поступил сигнал DCL. В руководстве указана возможная проблема регулировки D21/D22 или привода двери.\nTK: Garaşylan wagtyň içinde DCL signaly gelmedi. Gollanmada D21/D22 sazlamasy ýa-da gapy hereketlendirijisi bilen bagly mesele görkezilýär.",
       "RU: Не обходить дверные блокировки. Проверка привода и контактов — сервисным специалистом.\nTK: Gapy blokirlemesini aýlap geçmäň. Hereketlendirijini we kontaktlary diňe hyzmat hünärmeni barlamalydyr.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("TKE / ThyssenKrupp", "ICON32 controller", "1041", "Door opening watchdog failure / Gapynyň açylmagyna gözegçilik ýalňyşlygy",
       "RU: Не поступил ожидаемый сигнал контроля двери. Руководство указывает возможную неправильную регулировку D21/D22 или сбой дверного привода.\nTK: Gapy gözegçiliginiň garaşylan signaly gelmedi. Gollanmada D21/D22 sazlamasynyň nädogry bolmagy ýa-da gapy hereketlendirijisiniň näsazlygy görkezilýär.",
       "RU: Не блокировать и не замыкать защитные контакты; вызвать сервисного специалиста.\nTK: Gorag kontaktlaryny blokirlemäň ýa-da birleşdirmäň; hyzmat hünärmenini çagyryň.",
       "TKE ICON32 Control System Fault Codes, стр. 3-34. https://shop-us.tkelevator.com/media/download_files/component_manuals/icon32_manual.pdf"),
      ("Schindler", "700P / CP38", "04", "Abnormal movement / Adaty däl hereket",
       "RU: Зафиксировано движение кабины, когда управление находится в режиме остановки. В таблице указана проблема ленточного тормоза как возможная причина.\nTK: Dolandyryş duruzma ýagdaýynda wagty kabinanyň hereketi hasaba alyndy. Tablisada lenta görnüşli tormoz meselesi mümkin sebäp hökmünde görkezilýär.",
       "RU: Не выполнять тесты тормоза самостоятельно. Остановить эксплуатацию и передать проверку лицензированному специалисту.\nTK: Tormoz synaglaryny özbaşdak geçirmäň. Lifti ulanmagy bes edip, barlagy ygtyýarly hünärmene tabşyryň.",
       "Schindler 700P maintenance instruction, CP38 fault table, раздел 6.2. https://mhub.fi/wp-content/uploads/2025/11/SCHINDLER-700P-VIANHAKUOHJE.pdf"),
      ("Schindler", "700P / CP38", "06", "SB feedback while stopped / Duranda SB ters aragatnaşyk signaly",
       "RU: Сигнал SB появился, когда лифт находился в остановленном состоянии; в таблице упомянуто неверное подключение обратной связи.\nTK: Lift durýan wagty SB signaly işjeňleşdi; tablisada ters aragatnaşygyň nädogry birikdirilmegi görkezilýär.",
       "RU: Проверку обратной связи выполнять только по руководству производителя.\nTK: Ters aragatnaşygy diňe öndürijiniň gollanmasy boýunça barlamaly.",
       "Schindler 700P maintenance instruction, CP38 fault table, раздел 6.2. https://mhub.fi/wp-content/uploads/2025/11/SCHINDLER-700P-VIANHAKUOHJE.pdf"),
      ("Schindler", "700P / CP38", "07", "SH safety contact fault / SH howpsuzlyk kontaktynyň ýalňyşlygy",
       "RU: Во время движения разомкнулся вспомогательный контакт SH/SH1 или связанный контакт безопасности. Возможна разомкнутая цепь безопасности.\nTK: Hereket wagty SH/SH1 ýa-da degişli howpsuzlyk kontakty açyldy. Howpsuzlyk zynjyrynyň üzülmegi mümkin.",
       "RU: Не шунтировать цепь безопасности. Лифт должен проверить квалифицированный специалист.\nTK: Howpsuzlyk zynjyryny köpri bilen birleşdirmäň. Lifti ökde hünärmen barlamalydyr.",
       "Schindler 700P maintenance instruction, CP38 fault table, раздел 6.2. https://mhub.fi/wp-content/uploads/2025/11/SCHINDLER-700P-VIANHAKUOHJE.pdf"),
      ("Schindler", "700P / CP38", "08", "SB auxiliary contact fault / SB kömekçi kontaktynyň ýalňyşlygy",
       "RU: Во время работы кабины разомкнулся вспомогательный контакт SB; руководство связывает это с разрывом цепи безопасности.\nTK: Kabina hereket edýän wagty SB kömekçi kontakty açyldy; gollanma muny howpsuzlyk zynjyrynyň üzülmegi bilen baglanyşdyrýar.",
       "RU: Не обходить контакты безопасности; диагностика только специалистом.\nTK: Howpsuzlyk kontaktlaryny aýlap geçmäň; anyklaýyş diňe hünärmen tarapyndan geçirilmelidir.",
       "Schindler 700P maintenance instruction, CP38 fault table, раздел 6.2. https://mhub.fi/wp-content/uploads/2025/11/SCHINDLER-700P-VIANHAKUOHJE.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.OC1", "Overcurrent during acceleration / Tizlenme wagty aşa tok",
       "RU: Преобразователь зарегистрировал перегрузку по току во время разгона.\nTK: Ýygylyk özgertijisi tizlenme wagtynda aşa tok ýagdaýyny hasaba aldy.",
       "RU: Проверить журнал привода и параметры по руководству FR-A800-ELV; работы внутри шкафа — только квалифицированному персоналу.\nTK: FR-A800-ELV gollanmasy boýunça hereketlendirijiniň ýazgylaryny we parametrlerini barlamaly; şkafyň içindäki işler diňe hünärmenlere degişli.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.OC2", "Overcurrent at constant speed / Üýtgemeýän tizlikde aşa tok",
       "RU: Защита по току сработала во время движения с постоянной скоростью.\nTK: Üýtgemeýän tizlikde hereket wagty tok goragy işledi.",
       "RU: Причину и параметры проверять по руководству конкретного привода; не выполнять электрические измерения без допуска.\nTK: Sebäbini we parametrleri degişli hereketlendirijiniň gollanmasy boýunça barlamaly; rugsatsyz elektrik ölçeglerini geçirmäň.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.OC3", "Overcurrent during deceleration/stop / Haýallama ýa-da durma wagty aşa tok",
       "RU: Защита по току сработала во время замедления или остановки.\nTK: Haýallama ýa-da durma wagty tok goragy işledi.",
       "RU: Проверка привода и двигателя должна выполняться по заводской процедуре специалистом.\nTK: Hereketlendirijini we motory diňe hünärmen öndürijiniň tertibi boýunça barlamalydyr.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.OV1", "Regenerative overvoltage during acceleration / Tizlenmede regeneratiw aşa naprýaženiýe",
       "RU: Перенапряжение в звене постоянного тока при разгоне.\nTK: Tizlenme wagty hemişelik tok zynjyrynda regeneratiw aşa naprýaženiýe.",
       "RU: Требуется диагностика тормозной/рекуперативной цепи по документации; не вскрывать привод под напряжением.\nTK: Tormoz/rekupirasiýa zynjyryny resminama boýunça anyklamak gerek; naprýaženiýe bar wagty özgertijini açmaň.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.OV2", "Regenerative overvoltage at constant speed / Üýtgemeýän tizlikde regeneratiw aşa naprýaženiýe",
       "RU: Перенапряжение зарегистрировано при постоянной скорости.\nTK: Üýtgemeýän tizlikde regeneratiw aşa naprýaženiýe hasaba alyndy.",
       "RU: Проверку выполнить по инструкции FR-A800-ELV с соблюдением требований электробезопасности.\nTK: Elektrik howpsuzlygy talaplaryny berjaý edip, FR-A800-ELV görkezmesi boýunça barlamaly.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.OV3", "Regenerative overvoltage during deceleration/stop / Haýallama ýa-da durmada regeneratiw aşa naprýaženiýe",
       "RU: Перенапряжение зарегистрировано при замедлении или остановке.\nTK: Haýallama ýa-da durma wagty regeneratiw aşa naprýaženiýe hasaba alyndy.",
       "RU: Нужна проверка рекуперативного режима и параметров специалистом.\nTK: Rekupirasiýa düzgünini we parametrleri hünärmen barlamalydyr.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.THT", "Inverter overload / Inwertoryň aşa ýüklenmegi",
       "RU: Сработала электронная тепловая защита преобразователя.\nTK: Ýygylyk özgertijisiniň elektron ýylylyk goragy işledi.",
       "RU: Проверить нагрузку, охлаждение и настройки только по сервисному руководству.\nTK: Ýüküň, sowadyşyň we sazlamalaryň ýagdaýyny diňe hyzmat gollanmasy boýunça barlamaly.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.THM", "Motor overload / Motoryň aşa ýüklenmegi",
       "RU: Сработала электронная тепловая защита двигателя.\nTK: Motoryň elektron ýylylyk goragy işledi.",
       "RU: Нужна проверка нагрузки и тепловой модели двигателя специалистом.\nTK: Hünärmen motoryň ýüküni we ýylylyk modelini barlamalydyr.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.FIN", "Heatsink overheat / Sowadyjy radiator aşa gyzdy",
       "RU: Перегрев радиатора преобразователя.\nTK: Ýygylyk özgertijisiniň sowadyjy radiatory aşa gyzdy.",
       "RU: Проверить вентиляцию и состояние охлаждения после безопасного отключения, силами специалиста.\nTK: Howpsuz öçürilenden soň howa çalşygyny we sowadyş ulgamyny hünärmen barlamalydyr.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.P24", "24 VDC power fault / 24 VDC iýmitlendiriş näsazlygy",
       "RU: Неисправность источника питания 24 В постоянного тока.\nTK: 24 V hemişelik tok iýmitlendiriş çeşmesiniň näsazlygy.",
       "RU: Проверка источника питания и цепей управления — только специалистом.\nTK: Iýmitlendiriş çeşmesini we dolandyryş zynjyrlaryny diňe hünärmen barlamalydyr.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.SER", "Inverter communication fault / Inwertoryň aragatnaşyk ýalňyşlygy",
       "RU: Ошибка связи преобразователя.\nTK: Ýygylyk özgertijisiniň aragatnaşyk ýalňyşlygy.",
       "RU: Проверить коммуникационную конфигурацию и журнал по документации конкретной системы.\nTK: Aragatnaşyk konfigurasiýasyny we ýazgylary degişli ulgamyň resminamalary boýunça barlamaly.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.OS", "Overspeed / Tizligiň rugsat edilen çäkden geçmegi",
       "RU: Обнаружено превышение скорости.\nTK: Rugsat edilen tizlikden ýokary hereket ýüze çykaryldy.",
       "RU: Потенциально опасное состояние: прекратить эксплуатацию, вызвать сервисного специалиста.\nTK: Bu howply ýagdaý bolup biler: lifti ulanmagy bes edip, hyzmat hünärmenini çagyryň.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
      ("Mitsubishi Electric", "FR-A800-ELV elevator drive", "E.EP", "Encoder phase fault / Enkoder fazasynyň ýalňyşlygy",
       "RU: Обнаружена ошибка фазы энкодера.\nTK: Enkoder fazasynyň ýalňyşlygy ýüze çykaryldy.",
       "RU: Требуется проверка обратной связи энкодера и подключения по заводской процедуре.\nTK: Enkoderiň ters aragatnaşygyny we birikmesini öndürijiniň tertibi boýunça barlamak gerek.",
       "Mitsubishi Electric FR-A800-ELV Instruction Manual, раздел 6.2. https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600709eng/ib0600709engc.pdf"),
    ]
    for brand, model, code, name, desc, checks, source in starter:
        db.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)", (brand,))
        mid = db.execute("SELECT id FROM manufacturers WHERE name=?", (brand,)).fetchone()[0]
        db.execute("INSERT OR IGNORE INTO models(manufacturer_id,name) VALUES(?,?)", (mid, model))
        model_id = db.execute("SELECT id FROM models WHERE manufacturer_id=? AND name=?", (mid, model)).fetchone()[0]
        db.execute("""INSERT OR IGNORE INTO errors(model_id,code,name,description,possible_causes,check_steps,urgency,safety_note,source_note)
          VALUES(?,?,?,?,?,?,?,?,?)""",
          (model_id, code, name, desc, "RU: Причины указаны в описании.\nTK: Mümkin sebäpler düşündirişde görkezilýär.",
           checks, "RU: Требуется специалист.\nTK: Hünärmen zerur.", "RU: Не выполнять ремонт самостоятельно.\nTK: Bejeriş işlerini özbaşdak geçirmäň.", source))
    db.commit()
    return db

class LiftGurtlyHil:
    def __init__(self, root):
        self.root, self.db = root, connect()
        self.lang = tk.StringVar(value="ru")
        self.lang_choice = tk.StringVar(value="Русский")
        self.last_logged_query = ""
        self.brand = tk.StringVar()
        self.model = tk.StringVar()
        self.query = tk.StringVar()
        self.only_favorites = False
        self.rows = []
        self.selected_id = None
        self.closing = False
        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry("1220x790")
        self.root.minsize(980, 650)
        self.root.configure(bg="#eef2f7")
        self.root.protocol("WM_DELETE_WINDOW", self.animate_exit)
        self.style()
        self.build_ui()
        self.refresh()

    def t(self, key):
        return TEXT[self.lang.get()].get(key, key)

    def style(self):
        s = ttk.Style()
        try: s.theme_use("clam")
        except tk.TclError: pass
        s.configure("TFrame", background="#eef2f7")
        s.configure("Card.TFrame", background="#ffffff")
        s.configure("TLabel", background="#eef2f7", foreground="#172033", font=("Segoe UI", 10))
        s.configure("Title.TLabel", background="#101c33", foreground="#ffffff", font=("Segoe UI", 19, "bold"))
        s.configure("Sub.TLabel", background="#101c33", foreground="#a9c2e8", font=("Segoe UI", 9))
        s.configure("CardTitle.TLabel", background="#ffffff", foreground="#15243b", font=("Segoe UI", 12, "bold"))
        s.configure("TButton", font=("Segoe UI", 9), padding=(10, 7), background="#e4ebf5")
        s.map("TButton", background=[("active", "#d4e2f5")])
        s.configure("Accent.TButton", background="#1769aa", foreground="#ffffff", padding=(12, 8))
        s.map("Accent.TButton", background=[("active", "#12578e")])
        s.configure("Treeview", font=("Segoe UI", 9), rowheight=31, background="#ffffff", fieldbackground="#ffffff")
        s.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e8eef6", foreground="#253650")
        s.configure("TCombobox", padding=6)
        s.configure("TEntry", padding=7)

    def build_ui(self):
        header = tk.Frame(self.root, bg="#101c33", height=86)
        header.pack(fill="x"); header.pack_propagate(False)
        tk.Label(header, text="LIFT", bg="#101c33", fg="#ffffff", font=("Segoe UI", 23, "bold")).pack(side="left", padx=(24, 2))
        tk.Label(header, text="GurtlyHil", bg="#101c33", fg="#38bdf8", font=("Segoe UI", 23, "bold")).pack(side="left")
        self.subtitle = ttk.Label(header, text=self.t("subtitle"), style="Sub.TLabel")
        self.subtitle.pack(side="left", padx=22, pady=(8,0))
        langbox = ttk.Combobox(header, textvariable=self.lang_choice, state="readonly", width=13, values=("Русский", "Türkmençe"))
        langbox.pack(side="right", padx=20)
        langbox.current(0)
        langbox.bind("<<ComboboxSelected>>", self.change_language)
        self.langbox = langbox
        self.version = tk.Label(header, text=f"v{APP_VERSION}", bg="#101c33", fg="#9fb4d0", font=("Segoe UI", 9))
        self.version.pack(side="right", padx=4)

        toolbar = tk.Frame(self.root, bg="#eef2f7", padx=18, pady=14)
        toolbar.pack(fill="x")
        self.brand_label = ttk.Label(toolbar, text=self.t("manufacturer")); self.brand_label.grid(row=0,column=0,sticky="w")
        self.brand_box = ttk.Combobox(toolbar, textvariable=self.brand, state="readonly", width=20)
        self.brand_box.grid(row=1,column=0,padx=(0,12),pady=(4,0),sticky="ew")
        self.brand_box.bind("<<ComboboxSelected>>", self.brand_changed)
        self.model_label = ttk.Label(toolbar, text=self.t("model")); self.model_label.grid(row=0,column=1,sticky="w")
        self.model_box = ttk.Combobox(toolbar, textvariable=self.model, state="readonly", width=20)
        self.model_box.grid(row=1,column=1,padx=(0,12),pady=(4,0),sticky="ew")
        self.model_box.bind("<<ComboboxSelected>>", lambda e:self.refresh())
        self.search_label = ttk.Label(toolbar, text=self.t("search_title")); self.search_label.grid(row=0,column=2,sticky="w")
        self.search_entry = ttk.Entry(toolbar, textvariable=self.query, width=35)
        self.search_entry.grid(row=1,column=2,padx=(0,12),pady=(4,0),sticky="ew")
        self.search_entry.bind("<KeyRelease>", self.search_changed)
        toolbar.columnconfigure(2,weight=1)
        self.fav_button = ttk.Button(toolbar, text=self.t("favorites"), command=self.toggle_favorites)
        self.fav_button.grid(row=1,column=3,padx=4)
        self.history_button = ttk.Button(toolbar, text=self.t("history"), command=self.show_history)
        self.history_button.grid(row=1,column=4,padx=4)

        actions = tk.Frame(self.root, bg="#eef2f7", padx=18, pady=(0,10))
        actions.pack(fill="x")
        self.import_button = ttk.Button(actions, text=self.t("import")+" CSV / JSON", style="Accent.TButton", command=self.import_data)
        self.import_button.pack(side="left", padx=(0,7))
        self.export_button = ttk.Button(actions, text=self.t("export")+" JSON", command=self.export_json)
        self.export_button.pack(side="left", padx=4)
        self.template_button = ttk.Button(actions, text=self.t("template"), command=self.export_template)
        self.template_button.pack(side="left", padx=4)
        self.counter = tk.Label(actions, text="", bg="#eef2f7", fg="#53657d", font=("Segoe UI",9))
        self.counter.pack(side="right", padx=6)

        content = tk.Frame(self.root, bg="#eef2f7", padx=18, pady=2)
        content.pack(fill="both", expand=True)
        left = tk.Frame(content, bg="#ffffff", highlightbackground="#dce4ef", highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0,10))
        right = tk.Frame(content, bg="#ffffff", width=430, highlightbackground="#dce4ef", highlightthickness=1)
        right.pack(side="right", fill="both", expand=True); right.pack_propagate(False)
        self.results_title = ttk.Label(left, text=self.t("results"), style="CardTitle.TLabel")
        self.results_title.pack(anchor="w", padx=14, pady=12)
        cols=("manufacturer","model","code","name")
        self.tree=ttk.Treeview(left, columns=cols, show="headings", selectmode="browse")
        for c,w in zip(cols,(115,125,105,220)):
            self.tree.heading(c,text=self.t(c if c in ("manufacturer","model","code","name") else c))
            self.tree.column(c,width=w,anchor="w")
        self.tree.pack(fill="both",expand=True,padx=10,pady=(0,10))
        self.tree.bind("<<TreeviewSelect>>",self.show_selected)
        self.details_title=ttk.Label(right,text=self.t("details"),style="CardTitle.TLabel")
        self.details_title.pack(anchor="w",padx=16,pady=12)
        self.detail_text=tk.Text(right,wrap="word",font=("Segoe UI",10),bg="#ffffff",fg="#26364d",relief="flat",padx=16,pady=8,spacing1=3,spacing3=5)
        self.detail_text.pack(fill="both",expand=True,padx=3,pady=(0,4))
        self.detail_text.configure(state="disabled")
        self.favorite_detail=ttk.Button(right,text="☆",command=self.toggle_selected_favorite)
        self.favorite_detail.pack(anchor="e",padx=14,pady=(0,12))
        footer=tk.Frame(self.root,bg="#fff4e5",padx=18,pady=9)
        footer.pack(fill="x",side="bottom")
        self.disclaimer=tk.Label(footer,text=self.t("safety"),bg="#fff4e5",fg="#874b12",font=("Segoe UI",8),wraplength=1180,justify="left")
        self.disclaimer.pack(fill="x")
        self.update_labels()

    def change_language(self, _event=None):
        self.lang.set("ru" if self.langbox.get()=="Русский" else "tk")
        self.update_labels()
        self.refresh()

    def update_labels(self):
        self.subtitle.configure(text=self.t("subtitle"))
        self.brand_label.configure(text=self.t("manufacturer")); self.model_label.configure(text=self.t("model"))
        self.search_label.configure(text=self.t("search_title"))
        self.search_entry.configure(foreground="#1f2937")
        self.fav_button.configure(text=self.t("favorites") if not self.only_favorites else self.t("all"))
        self.history_button.configure(text=self.t("history"))
        self.import_button.configure(text=self.t("import")+" CSV / JSON")
        self.export_button.configure(text=self.t("export")+" JSON")
        self.template_button.configure(text=self.t("template"))
        self.results_title.configure(text=self.t("results")); self.details_title.configure(text=self.t("details"))
        self.disclaimer.configure(text=self.t("safety"))
        for c,k in zip(("manufacturer","model","code","name"),("manufacturer_l","model_l","code","name")):
            self.tree.heading(c,text=self.t(k))

    def brand_changed(self,_event=None):
        self.update_models()
        self.refresh()

    def update_models(self):
        if self.brand.get()==self.t("all_brands") or not self.brand.get():
            names=[r[0] for r in self.db.execute("SELECT DISTINCT name FROM models ORDER BY name")]
        else:
            names=[r[0] for r in self.db.execute("SELECT m.name FROM models m JOIN manufacturers f ON f.id=m.manufacturer_id WHERE f.name=? ORDER BY m.name",(self.brand.get(),))]
        self.model_box["values"]=(self.t("all_models"),*names)
        self.model.set(self.t("all_models"))

    def search_changed(self,_event=None):
        if hasattr(self,"search_job") and self.search_job:
            self.root.after_cancel(self.search_job)
        self.search_job=self.root.after(220,self.refresh)

    def refresh(self):
        if not hasattr(self,"tree"): return
        all_brands=self.t("all_brands"); all_models=self.t("all_models")
        brands=[r[0] for r in self.db.execute("SELECT name FROM manufacturers ORDER BY name")]
        self.brand_box["values"]=(all_brands,*brands)
        if not self.brand.get() or self.brand.get() not in self.brand_box["values"]: self.brand.set(all_brands)
        if not self.model.get(): self.model.set(all_models)
        if self.brand.get()==all_brands:
            model_names=[r[0] for r in self.db.execute("SELECT DISTINCT name FROM models ORDER BY name")]
        else:
            model_names=[r[0] for r in self.db.execute("SELECT m.name FROM models m JOIN manufacturers f ON f.id=m.manufacturer_id WHERE f.name=? ORDER BY m.name",(self.brand.get(),))]
        self.model_box["values"]=(all_models,*model_names)
        if self.model.get() not in self.model_box["values"]: self.model.set(all_models)
        sql="""SELECT e.*,m.name AS model,f.name AS manufacturer,
               EXISTS(SELECT 1 FROM favorites z WHERE z.error_id=e.id) AS favorite
               FROM errors e JOIN models m ON m.id=e.model_id JOIN manufacturers f ON f.id=m.manufacturer_id WHERE 1=1"""
        args=[]
        if self.brand.get()!=all_brands: sql+=" AND f.name=?";args.append(self.brand.get())
        if self.model.get()!=all_models: sql+=" AND m.name=?";args.append(self.model.get())
        q=self.query.get().strip()
        if len(q)>=2 and q!=self.last_logged_query:
            self.db.execute("INSERT INTO search_history(query) VALUES(?)",(q,)); self.db.commit(); self.last_logged_query=q
        elif len(q)<2:
            self.last_logged_query=""
        if q:
            sql+=" AND (e.code LIKE ? OR e.name LIKE ? OR e.description LIKE ? OR f.name LIKE ? OR m.name LIKE ?)"
            args.extend([f"%{q}%"]*5)
        if self.only_favorites: sql+=" AND EXISTS(SELECT 1 FROM favorites z WHERE z.error_id=e.id)"
        sql+=" ORDER BY f.name,m.name,e.code LIMIT 1500"
        self.rows=self.db.execute(sql,args).fetchall()
        self.tree.delete(*self.tree.get_children())
        for r in self.rows:
            self.tree.insert("", "end", iid=str(r["id"]), values=(r["manufacturer"],r["model"],r["code"],r["name"]),tags=("favorite" if r["favorite"] else "normal",))
        self.tree.tag_configure("favorite",foreground="#b7791f")
        total=self.db.execute("SELECT COUNT(*) FROM errors").fetchone()[0]
        self.counter.configure(text=f"{self.t('count')}: {total}  •  {self.t('shown')}: {len(self.rows)}")
        if self.rows:
            self.set_details(self.t("empty"))
        else:
            self.set_details(self.t("empty_fav") if self.only_favorites else self.t("no_data"))
        self.favorite_detail.configure(text="☆")

    def set_details(self,value):
        self.detail_text.configure(state="normal");self.detail_text.delete("1.0","end")
        self.detail_text.insert("1.0",value);self.detail_text.configure(state="disabled")
        self.selected_id=None

    def show_selected(self,_event=None):
        sel=self.tree.selection()
        if not sel:return
        error_id=int(sel[0])
        r=self.db.execute("""SELECT e.*,m.name AS model,f.name AS manufacturer,
          EXISTS(SELECT 1 FROM favorites z WHERE z.error_id=e.id) AS favorite
          FROM errors e JOIN models m ON m.id=e.model_id JOIN manufacturers f ON f.id=m.manufacturer_id WHERE e.id=?""",(error_id,)).fetchone()
        if not r:return
        self.selected_id=error_id
        labels=(("manufacturer_l","manufacturer"),("model_l","model"),("code","code"),("name","name"),("description","description"),("possible_causes","possible_causes"),("check_steps","check_steps"),("urgency","urgency"),("safety_note","safety_note"),("source_note","source_note"))
        content="\n\n".join(f"{self.t(label)}\n{r[field] or '—'}" for label,field in labels)
        self.detail_text.configure(state="normal");self.detail_text.delete("1.0","end");self.detail_text.insert("1.0",content);self.detail_text.configure(state="disabled")
        self.favorite_detail.configure(text="★ В избранном" if r["favorite"] else "☆ В избранное")

    def toggle_selected_favorite(self):
        if self.selected_id is None:return
        exists=self.db.execute("SELECT 1 FROM favorites WHERE error_id=?",(self.selected_id,)).fetchone()
        if exists:self.db.execute("DELETE FROM favorites WHERE error_id=?",(self.selected_id,))
        else:self.db.execute("INSERT OR IGNORE INTO favorites(error_id) VALUES(?)",(self.selected_id,))
        self.db.commit();self.refresh()

    def toggle_favorites(self):
        self.only_favorites=not self.only_favorites
        self.fav_button.configure(text=self.t("all") if self.only_favorites else self.t("favorites"))
        self.refresh()

    def show_history(self):
        win=tk.Toplevel(self.root);win.title(self.t("history"));win.geometry("520x420");win.configure(bg="#ffffff")
        ttk.Label(win,text=self.t("history"),style="CardTitle.TLabel").pack(anchor="w",padx=16,pady=12)
        box=tk.Listbox(win,font=("Segoe UI",10),relief="flat",bg="#f5f8fc")
        box.pack(fill="both",expand=True,padx=16,pady=8)
        history=self.db.execute("SELECT query,searched_at FROM search_history ORDER BY id DESC LIMIT 100").fetchall()
        for row in history:box.insert("end",f"{row['searched_at']}  —  {row['query']}")
        if not history:box.insert("end",self.t("empty_hist"))
        ttk.Button(win,text=self.t("close"),command=win.destroy).pack(anchor="e",padx=16,pady=12)

    def import_data(self):
        path=filedialog.askopenfilename(filetypes=[("Данные CSV / JSON","*.csv *.json"),("CSV","*.csv"),("JSON","*.json")])
        if not path:return
        try:
            if path.lower().endswith(".json"):
                with open(path,"r",encoding="utf-8-sig") as f: rows=json.load(f)
                if isinstance(rows,dict):rows=rows.get("errors",[])
            else:
                with open(path,"r",encoding="utf-8-sig",newline="") as f:rows=list(csv.DictReader(f))
            if not isinstance(rows,list) or (rows and not {"manufacturer","model","code"}.issubset(rows[0])):
                raise ValueError(self.t("required"))
            count=0
            for row in rows:
                brand=str(row.get("manufacturer") or "").strip()
                model=str(row.get("model") or "").strip()
                code=str(row.get("code") or "").strip()
                if not brand or not model or not code:continue
                self.db.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)",(brand,))
                mid=self.db.execute("SELECT id FROM manufacturers WHERE name=?",(brand,)).fetchone()[0]
                self.db.execute("INSERT OR IGNORE INTO models(manufacturer_id,name) VALUES(?,?)",(mid,model))
                model_id=self.db.execute("SELECT id FROM models WHERE manufacturer_id=? AND name=?",(mid,model)).fetchone()[0]
                values=[str(row.get(k) or "") for k in FIELDS]
                self.db.execute("""INSERT INTO errors(model_id,code,name,description,possible_causes,check_steps,urgency,safety_note,source_note)
                VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(model_id,code) DO UPDATE SET
                name=excluded.name,description=excluded.description,possible_causes=excluded.possible_causes,
                check_steps=excluded.check_steps,urgency=excluded.urgency,safety_note=excluded.safety_note,source_note=excluded.source_note""",[model_id,code]+values)
                count+=1
            self.db.commit();self.only_favorites=False;self.refresh()
            messagebox.showinfo(APP_NAME,self.t("import_ok")+str(count))
        except Exception as exc:
            self.db.rollback();messagebox.showerror(APP_NAME,str(exc) or self.t("bad_file"))

    def export_json(self):
        path=filedialog.asksaveasfilename(defaultextension=".json",initialfile="LiftGurtlyHil-database.json",filetypes=[("JSON","*.json")])
        if not path:return
        rows=self.db.execute("""SELECT f.name AS manufacturer,m.name AS model,e.code,e.name,e.description,e.possible_causes,e.check_steps,e.urgency,e.safety_note,e.source_note
        FROM errors e JOIN models m ON m.id=e.model_id JOIN manufacturers f ON f.id=m.manufacturer_id ORDER BY f.name,m.name,e.code""").fetchall()
        with open(path,"w",encoding="utf-8") as f:json.dump([dict(r) for r in rows],f,ensure_ascii=False,indent=2)
        messagebox.showinfo(APP_NAME,self.t("export_ok"))

    def export_template(self):
        path=filedialog.asksaveasfilename(defaultextension=".csv",initialfile="LiftGurtlyHil_errors_template.csv",filetypes=[("CSV","*.csv")])
        if not path:return
        with open(path,"w",encoding="utf-8-sig",newline="") as f:csv.DictWriter(f,fieldnames=COLUMNS).writeheader()
        messagebox.showinfo(APP_NAME,self.t("template_ok"))

    def animate_exit(self):
        if self.closing:return
        self.closing=True
        try:
            def fade(a=1.0):
                a-=0.08
                if a<=0:self.db.close();self.root.destroy();return
                self.root.attributes("-alpha",a);self.root.after(18,lambda:fade(a))
            fade()
        except tk.TclError:self.db.close();self.root.destroy()

def draw_brand(canvas):
    canvas.create_rectangle(0,0,660,250,fill="#f8fbff",outline="")
    canvas.create_rectangle(44,35,204,195,fill="#1e3a8a",outline="")
    canvas.create_rectangle(85,62,163,168,fill="#0f172a",outline="")
    canvas.create_rectangle(91,67,122,163,fill="#e2e8f0",outline="")
    canvas.create_rectangle(127,67,157,163,fill="#cbd5e1",outline="")
    canvas.create_polygon(124,43,142,62,106,62,fill="#fbbf24",outline="")
    canvas.create_polygon(124,190,142,171,106,171,fill="#fbbf24",outline="")
    canvas.create_text(238,105,text="Lift",anchor="w",fill="#0f172a",font=("Segoe UI",43,"bold"))
    canvas.create_text(329,105,text="GurtlyHil",anchor="w",fill="#0ea5e9",font=("Segoe UI",43,"bold"))
    canvas.create_text(241,159,text="LIFTLER  •  HYZMAT  •  YGTYBARLYLYK",anchor="w",fill="#475569",font=("Segoe UI",11))

def launch():
    root=tk.Tk();root.withdraw()
    splash=tk.Toplevel(root);splash.overrideredirect(True);splash.configure(bg="#f8fbff")
    width,height=660,250
    x=(splash.winfo_screenwidth()-width)//2;y=(splash.winfo_screenheight()-height)//2
    splash.geometry(f"{width}x{height}+{x}+{y}");splash.attributes("-alpha",0.0)
    canvas=tk.Canvas(splash,width=width,height=height,bg="#f8fbff",highlightthickness=0);canvas.pack(fill="both",expand=True)
    draw_brand(canvas);canvas.create_text(330,222,text=f"v{APP_VERSION}  •  maglumatlar binýady ýüklenýär",fill="#64748b",font=("Segoe UI",9))
    def open_main():
        splash.destroy();root.deiconify();LiftGurtlyHil(root)
    def fade(a=0.0):
        a=min(1.0,a+0.08);splash.attributes("-alpha",a)
        if a<1:splash.after(22,lambda:fade(a))
        else:splash.after(700,open_main)
    fade();root.mainloop()

if __name__=="__main__":
    launch()
