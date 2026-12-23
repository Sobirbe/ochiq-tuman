# Glossary — terminology standard (Phase 13.1)

One term per concept per language. New strings, labels and definitions must
use these forms; deviations found in proofreading are listed in
`docs/LANGUAGE_QA.md`. Karakalpak forms are drafted and await native review.

| Concept | O‘zbekcha (uz) | Ўзбекча (cy) | Qaraqalpaqsha (kaa) | Русский (ru) | English (en) |
|---|---|---|---|---|---|
| district | tuman | туман | rayon | район | district (tuman) |
| region | hudud | ҳудуд | aymaq | регион | region |
| city | shahar | шаҳар | qala | город | city |
| mahalla | mahalla | маҳалла | máhálle | махалля (pl. махалли) | mahalla |
| indicator | ko‘rsatkich | кўрсаткич | kórsetkish | показатель | indicator |
| definition | ta’rif | таъриф | anıqlama | определение | definition |
| source | manba | манба | derek | источник | source |
| value | qiymat | қиймат | mánis | значение | value |
| unit (of measurement) | o‘lchov birligi | ўлчов бирлиги | ólshew birligi | единица измерения | unit of measurement |
| spatial support | fazoviy qamrov | фазовий қамров | keńislik qamtıwı | пространственная поддержка | spatial support |
| regional context | hududiy kontekst | ҳудудий контекст | aymaq kontekstı | региональный контекст | regional context |
| national context | milliy kontekst | миллий контекст | milliy kontekst | национальный контекст | national context |
| modelled | modellashtirilgan | моделлаштирилган | modellestirilgen | модельный | modelled |
| derived/calculated | hisoblangan | ҳисобланган | esaplanǵan | расчётный | derived |
| official | rasmiy | расмий | rásmiy | официальный | official |
| secondary (source) | ikkilamchi manba | иккиламчи манба | ekinshi derek | вторичный источник | secondary |
| budget | byudjet | бюджет | byudjet | бюджет | budget |
| participatory budget | tashabbusli byudjet | ташаббусли бюджет | baslama byudjeti | инициативный бюджет | participatory budget |
| execution (budget) | ijro | ижро | orınlanıw | исполнение | execution |
| allocated | ajratilgan | ажратилган | ajıratılǵan | выделено | allocated |
| current (nominal) prices | joriy narxlar | жорий нархлар | házirgi bahalar | текущие цены | current prices |
| per capita | jon boshiga | жон бошига | jan basına | на душу населения | per capita |
| rank | reyting | рейтинг | reyting | ранг | rank |
| percentile | foizil | фоизл | procentil | перцентиль | percentile |
| missing (value) | yetishmayotgan | етишмаётган | jetispeytuǵın | отсутствующий | missing |
| projection | prognoz | прогноз | prognoz | прогноз | projection |
| codebook | kodeks | кодекс | kodeks | кодекс | codebook |
| panel (data) | panel | панел | panel | панель | panel |
| season (Open Budget) | mavsum | мавсум | máwsim | сезон | season |
| population | aholi | аҳоли | xalıq | население | population |
| employment | bandlik / band aholi | бандлик / банд аҳоли | bántlik | занятость | employment |
| wage | ish haqi | иш ҳақи | miynet haqı | заработная плата | wage |
| dwellings | uy-joy / turar joy | уй-жой / турар жой | úy-jay | жильё / жилые помещения | dwellings |
| sewage | kanalizatsiya | канализация | kanalizaciya | канализация | sewage/sewerage |
| vegetation cover | o‘simlik qoplami | ўсимлик қоплами | ósimlik qaplamı | растительный покров | vegetation cover |

## Orthography rules

- Uzbek Latin: **o‘ / g‘** with U+2018 (‘), tutuq belgisi with U+2019 (’):
  `o‘zbek`, `g‘olib`, but `ma’lumot`, `ta’rif`, `e’lon`. Never ASCII `'`
  in Uzbek text. Enforced by `scripts/check_site.py` on translation rows.
- Karakalpak Latin glyphs: **Áá Ǵǵ Íı Ńń Óó Úú** (e.g. `mákan`, `ǵa`,
  `turaqlı`, `tańlaw`, `ólshew`, `úy`). Do not substitute Uzbek o‘/g‘ or
  plain a/g/i/n/o/u where the Karakalpak letter is required.
- Budget is **byudjet** in Uzbek Latin (not `budjet`); checker-enforced in
  pages, language file and registry after the Phase 13.1 sweep.
- Numbers are formatted with `Intl.NumberFormat` per interface language;
  dates in prose are written out per language (e.g. freshness line:
  “2026-yil 23-dekabr”, “23 December 2026”, “23 декабря 2026 г.”,
  “2026-jıl 23-dekabr”). Ranges use an en dash (2010–2026) in all languages.
- Indicator labels keep the unit in parentheses where the registry does;
  definitions state the unit separately and must not contradict the label.
