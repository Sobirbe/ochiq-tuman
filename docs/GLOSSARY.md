# Glossary — terminology standard (Phase 13.1)

One term per concept per language. New strings, labels and definitions must
use these forms; deviations found in proofreading are listed in
`docs/LANGUAGE_QA.md`. Karakalpak forms are drafted and await native review.

| Concept | Özbekça (uz) | Ўзбекча (cy) | Qaraqalpaqsha (kaa) | Русский (ru) | English (en) |
|---|---|---|---|---|---|
| district | tuman | туман | rayon | район | district (tuman) |
| region | hudud | ҳудуд | aymaq | регион | region |
| city | şahar | шаҳар | qala | город | city |
| mahalla | mahalla | маҳалла | máhálle | махалля (pl. махалли) | mahalla |
| indicator | körsatkiç | кўрсаткич | kórsetkish | показатель | indicator |
| definition | taʼrif | таъриф | anıqlama | определение | definition |
| source | manba | манба | derek | источник | source |
| value | qiymat | қиймат | mánis | значение | value |
| unit (of measurement) | ölçov birligi | ўлчов бирлиги | ólshew birligi | единица измерения | unit of measurement |
| spatial support | fazoviy qamrov | фазовий қамров | keńislik qamtıwı | пространственная поддержка | spatial support |
| regional context | hududiy kontekst | ҳудудий контекст | aymaq kontekstı | региональный контекст | regional context |
| national context | milliy kontekst | миллий контекст | milliy kontekst | национальный контекст | national context |
| modelled | modellaştirilgan | моделлаштирилган | modellestirilgen | модельный | modelled |
| derived/calculated | hisoblangan | ҳисобланган | esaplanǵan | расчётный | derived |
| official | rasmiy | расмий | rásmiy | официальный | official |
| secondary (source) | ikkilamchi manba | иккиламчи манба | ekinshi derek | вторичный источник | secondary |
| budget | byudjet | бюджет | byudjet | бюджет | budget |
| participatory budget | taşabbusli byudjet | ташаббусли бюджет | baslama byudjeti | инициативный бюджет | participatory budget |
| execution (budget) | ijro | ижро | orınlanıw | исполнение | execution |
| allocated | ajratilgan | ажратилган | ajıratılǵan | выделено | allocated |
| current (nominal) prices | joriy narxlar | жорий нархлар | házirgi bahalar | текущие цены | current prices |
| per capita | jon boşiga | жон бошига | jan basına | на душу населения | per capita |
| rank | reyting | рейтинг | reyting | ранг | rank |
| percentile | foizil | фоизл | procentil | перцентиль | percentile |
| missing (value) | yetişmayotgan | етишмаётган | jetispeytuǵın | отсутствующий | missing |
| projection | prognoz | прогноз | prognoz | прогноз | projection |
| codebook | kodeks | кодекс | kodeks | кодекс | codebook |
| panel (data) | panel | панел | panel | панель | panel |
| season (Open Budget) | mavsum | мавсум | máwsim | сезон | season |
| population | aholi | аҳоли | xalıq | население | population |
| employment | bandlik / band aholi | бандлик / банд аҳоли | bántlik | занятость | employment |
| wage | iş haqi | иш ҳақи | miynet haqı | заработная плата | wage |
| dwellings | uy-joy / turar joy | уй-жой / турар жой | úy-jay | жильё / жилые помещения | dwellings |
| sewage | kanalizatsiya | канализация | kanalizaciya | канализация | sewage/sewerage |
| vegetation cover | ösimlik qoplami | ўсимлик қоплами | ósimlik qaplamı | растительный покров | vegetation cover |

## Orthography rules

- Uzbek Latin follows law **ZRU-1184** (21 Oct 2026, effective 22 Apr 2027):
  **Öö Ğğ Şş Çç** replace the former o‘/g‘/sh/ch spellings (`Özbek`,
  `ğolib`, `şahar`, `Çilonzor`); `ng` is no longer a letter but its
  spelling is unchanged (`Bulunğur`
  keeps `ng`); the tutuq belgisi remains, written **ʼ** (U+02BC):
  `maʼlumot`, `taʼrif`, `eʼlon`. Never ASCII `'` in Uzbek text.
  Converter/folding rules live in `scripts/uz_latn.py`; enforced by
  `scripts/check_site.py` on Uzbek Latin strings (see
  `docs/LANGUAGE_QA.md` for the documented exceptions: search aliases,
  verbatim citations, other-language proper names, URLs/slugs/codes).
  Search accepts both spellings (Özbek/O'zbek, Toşkent/Toshkent).
- Karakalpak Latin glyphs: **Áá Ǵǵ Íı Ńń Óó Úú** (e.g. `mákan`, `ǵa`,
  `turaqlı`, `tańlaw`, `ólshew`, `úy`). Karakalpak orthography is not
  changed by ZRU-1184; do not substitute Uzbek letters or plain
  a/g/i/n/o/u where the Karakalpak letter is required.
- Budget is **byudjet** in Uzbek Latin (not `budjet`); checker-enforced in
  pages, language file and registry after the Phase 13.1 sweep.
- Numbers are formatted with `Intl.NumberFormat` per interface language;
  dates in prose are written out per language (e.g. freshness line:
  “2026-yil 23-dekabr”, “23 December 2026”, “23 декабря 2026 г.”,
  “2026-jıl 23-dekabr”). Ranges use an en dash (2010–2026) in all languages.
- Indicator labels keep the unit in parentheses where the registry does;
  definitions state the unit separately and must not contradict the label.
