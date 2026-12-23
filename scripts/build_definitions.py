#!/usr/bin/env python3
"""Phase 13.1 language quality: formal indicator definitions, five languages.

Generates a definition for every registry indicator from registry fields only
(label, unit, spatial support, quality flag, calculation/source documented in
the codebook). No methodology is invented: for official series the text states
that the source's own methodological definition has not yet been reproduced
and that the definition describes the published series only. Definitions are
drafted, not native-reviewed; Karakalpak especially awaits native review
(docs/LANGUAGE_QA.md).

Run from repo root: python3 scripts/build_definitions.py
Then regenerate the codebook/manifest: python3 scripts/build_data_centre.py
Idempotent: rerunning reproduces identical registry definitions.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "data" / "indicator_registry.json"
STATUS = ("drafted 2026-12-23 from registry fields (Phase 13.1); "
          "native review pending, Karakalpak especially; "
          "source methodological definition not yet reproduced for official series")

LANGS = ["uz-Latn", "uz-Cyrl", "kaa", "ru", "en"]

GEO = {
 "district_measured": {
  "en": "given for each district (tuman) and city of Uzbekistan",
  "uz-Latn": "O‘zbekistonning har bir tumani va shahri bo‘yicha beriladi",
  "uz-Cyrl": "Ўзбекистоннинг ҳар бир тумани ва шаҳри бўйича берилади",
  "kaa": "Ózbekstannıń hár bir rayonı hám qalası boyınsha beriledi",
  "ru": "приводится по каждому району и городу Узбекистана"},
 "district_aggregated_grid": {
  "en": "aggregated from gridded or modelled data over district boundaries (205 groups; Namangan city and Namangan district combined, never split)",
  "uz-Latn": "tuman chegaralari bo‘yicha panjara/modellashtirilgan ma’lumotlardan yig‘iladi (205 guruh; Namangan shahri va Namangan tumani birlashtirilgan, ajratilmaydi)",
  "uz-Cyrl": "туман чегаралари бўйича панжара/моделлаштирилган маълумотлардан йиғилади (205 гуруҳ; Наманган шаҳри ва Наманган тумани бирлаштирилган, ажратилмайди)",
  "kaa": "rayon shegaraları boyınsha tor/modellestirilgen maǵlıwmatlardan jıynaladı (205 topar; Namangan qalası hám Namangan rayonı birlestirilgen, ajıratılmaydı)",
  "ru": "агрегируется из сеточных или модельных данных по границам районов (205 групп; город Наманган и Наманганский район объединены и не разделяются)"},
 "point_station": {
  "en": "a modelled value at the district reference point; it is neither a district mean nor a station measurement",
  "uz-Latn": "tuman tayanch nuqtasidagi modellashtirilgan qiymat bo‘lib, tuman o‘rtachasi ham, stansiya o‘lchovi ham emas",
  "uz-Cyrl": "туман таянч нуқтасидаги моделлаштирилган қиймат бўлиб, туман ўртачаси ҳам, станция ўлчови ҳам эмас",
  "kaa": "rayon tayanısh noqatındaǵı modellestirilgen mánis bolıp, rayon ortashası da, stanciya ólshewi de emes",
  "ru": "модельное значение в опорной точке района; это не среднее по району и не станционное измерение"},
 "regional_context": {
  "en": "published only at region level; it is regional context, not a district value, and must not be copied into districts or used to rank them",
  "uz-Latn": "faqat hudud darajasida e’lon qilinadi; bu hududiy kontekst bo‘lib, tuman qiymati emas va tumanlarga ko‘chirilmasligi hamda tumanlarni reytinglashda ishlatilmasligi kerak",
  "uz-Cyrl": "фақат ҳудуд даражасида эълон қилинади; бу ҳудудий контекст бўлиб, туман қиймати эмас ва туманларга кўчирилмаслиги ҳамда туманларни рейтинглашда ишлатилмаслиги керак",
  "kaa": "tek aymaq dárejesinde járiyalanadı; bul aymaq kontekstı bolıp, rayon mánisi emes hám rayonlarǵa kóshirilmesligi hám rayonlardı reytinglewde qollanılmaslıǵı kerek",
  "ru": "публикуется только на уровне региона; это региональный контекст, а не районное значение, и его нельзя переносить на районы или использовать для их ранжирования"},
 "national_context": {
  "en": "published only at national level; it is national context, not a district or regional value",
  "uz-Latn": "faqat milliy darajada e’lon qilinadi; bu milliy kontekst bo‘lib, tuman yoki hudud qiymati emas",
  "uz-Cyrl": "фақат миллий даражада эълон қилинади; бу миллий контекст бўлиб, туман ёки ҳудуд қиймати эмас",
  "kaa": "tek milliy dárejede járiyalanadı; bul milliy kontekst bolıp, rayon yaki aymaq mánisi emes",
  "ru": "публикуется только на национальном уровне; это национальный контекст, а не районное или региональное значение"},
}

FIRST = {
 "en": "The indicator “{label}” is {geo}. Its unit of measurement is {unit}.",
 "uz-Latn": "«{label}» ko‘rsatkichi {geo}. O‘lchov birligi — {unit}.",
 "uz-Cyrl": "«{label}» кўрсаткичи {geo}. Ўлчов бирлиги — {unit}.",
 "kaa": "«{label}» kórsetkishi {geo}. Ólshew birligi — {unit}.",
 "ru": "Показатель «{label}» {geo}. Единица измерения — {unit}.",
}

QUALITY = {
 "official": {
  "en": "The values are the official series as published by the source named in the registry, reproduced without modification except for documented exclusions of placeholder years. The source’s own methodological definition has not yet been reproduced here; this definition therefore describes the published series only and must not be read as the source’s methodology.",
  "uz-Latn": "Qiymatlar reyestrda ko‘rsatilgan manba e’lon qilgan rasmiy qator bo‘lib, hujjatlashtirilgan o‘rinbosar (nol) yillar chiqarib tashlangani bundan mustasno, o‘zgartirilmasdan keltiriladi. Manbaning o‘z metodologik ta’rifi bu yerda hali keltirilmagan; shuning uchun ushbu ta’rif faqat e’lon qilingan qatorni tavsiflaydi va manba metodologiyasi deb o‘qilmasligi kerak.",
  "uz-Cyrl": "Қийматлар реестрда кўрсатилган манба эълон қилган расмий қатор бўлиб, ҳужжатлаштирилган ўринбосар (нол) йиллар чиқариб ташлангани бундан мустасно, ўзгартирилмасдан келтирилади. Манбанинг ўз методологик таърифи бу ерда ҳали келтирилмаган; шунинг учун ушбу таъриф фақат эълон қилинган қаторни тавсифлайди ва манба методологияси деб ўқилмаслиги керак.",
  "kaa": "Mánisler reestrde kórsetilgen derek járiyalaǵan rásmiy qatar bolıp, hújjetlestirilgen orınbasar (nol) jıllar shıǵarıp taslanǵanı bunnan tısqarı, ózgertilmesden keltiriledi. Derektiń óz metodologiyalıq anıqlaması bul jerde ele keltirilmegen; sonlıqtan bul anıqlama tek járiyalanǵan qatardı sıpatlaydı hám derek metodologiyası dep oqılmaslıǵı kerek.",
  "ru": "Значения представляют собой официальный ряд, опубликованный источником, указанным в реестре, и воспроизводятся без изменений, за исключением документированных исключений лет-заполнителей. Собственное методологическое определение источника здесь ещё не воспроизведено; поэтому данное определение описывает только опубликованный ряд и не должно читаться как методология источника."},
 "derived": {
  "en": "The values are derived by Ochiq Tuman from the published sources named in the registry; the exact calculation is recorded in the calculation field of the codebook, and missing source values remain missing, never zero.",
  "uz-Latn": "Qiymatlar Ochiq Tuman tomonidan reyestrda ko‘rsatilgan e’lon qilingan manbalardan hisoblanadi; aniq hisoblash kodeksning hisoblash maydonida yozilgan, yetishmayotgan manba qiymatlari esa nolga aylantirilmasdan yetishmayotgan holda qoladi.",
  "uz-Cyrl": "Қийматлар Ochiq Tuman томонидан реестрда кўрсатилган эълон қилинган манбалардан ҳисобланади; аниқ ҳисоблаш кодекснинг ҳисоблаш майдонида ёзилган, етишмаётган манба қийматлари эса нолга айлантирилмасдан етишмаётган ҳолда қолади.",
  "kaa": "Mánisler Ochiq Tuman tárepinen reestrde kórsetilgen járiyalanǵan dereklerden esaplanadı; anıq esaplaw kodekstiń esaplaw maydanında jazılǵan, jetispeytuǵın derek mánisleri bolsa nolge aylandırılmasdan jetispeytuǵın halda qaladı.",
  "ru": "Значения рассчитываются Ochiq Tuman из опубликованных источников, указанных в реестре; точный расчёт записан в поле расчёта кодекса, а отсутствующие исходные значения остаются отсутствующими и никогда не превращаются в ноль."},
 "modelled": {
  "en": "The values are modelled estimates, not direct measurements and not official statistics; the model and source are named in the registry, and within-district spread and coverage are published where the source allows.",
  "uz-Latn": "Qiymatlar bevosita o‘lchovlar ham, rasmiy statistika ham bo‘lmagan modellashtirilgan baholardir; model va manba reyestrda ko‘rsatilgan, tuman ichidagi tarqalish va qamrov esa manba imkon bergan joyda e’lon qilinadi.",
  "uz-Cyrl": "Қийматлар бевосита ўлчовлар ҳам, расмий статистика ҳам бўлмаган моделлаштирилган баҳолардир; модель ва манба реестрда кўрсатилган, туман ичидаги тарқалиш ва қамров эса манба имкон берган жойда эълон қилинади.",
  "kaa": "Mánisler tikkeley ólshewler de, rásmiy statistika da bolmaǵan modellestirilgen bahalardur; model hám derek reestrde kórsetilgen, rayon ishindegi tarqalıw hám qamtıw bolsa derek imkan bergen jerde járiyalanadı.",
  "ru": "Значения являются модельными оценками, а не прямыми измерениями и не официальной статистикой; модель и источник указаны в реестре, а внутрирайонный разброс и охват публикуются там, где это позволяет источник."},
 "secondary": {
  "en": "The values come from a secondary compilation of portal statistics, cross-checked against official reporting as documented; they are flagged secondary and are not an official statistical release.",
  "uz-Latn": "Qiymatlar portal statistikasining ikkilamchi jamlanmasidan olingan va hujjatlashtirilganidek rasmiy xabarlar bilan solishtirilgan; ular ikkilamchi deb belgilangan va rasmiy statistik nashr emas.",
  "uz-Cyrl": "Қийматлар портал статистикасининг иккиламчи жамланмасидан олинган ва ҳужжатлаштирилганидек расмий хабарлар билан солиштирилган; улар иккиламчи деб белгиланган ва расмий статистик нашр эмас.",
  "kaa": "Mánisler portal statistikasınıń ekinshi jıynaǵınan alınǵan hám hújjetlestirilgenindey rásmiy xabarlar menen salıstırılǵan; olar ekinshi dep belgilengen hám rásmiy statistikalıq basılım emes.",
  "ru": "Значения взяты из вторичной компиляции статистики портала и сверены с официальной отчётностью, как задокументировано; они помечены как вторичные и не являются официальным статистическим выпуском."},
 "modelled_projection": {
  "en": "The values are a trend projection, not observed data; the base year, assumptions, scenarios and backtest errors are documented in docs/PROJECTIONS.md, and projected values are never spliced into the observed series.",
  "uz-Latn": "Qiymatlar kuzatilgan ma’lumot emas, tendensiya prognozidir; bazaviy yil, farazlar, ssenariylar va orqaga tekshirish xatolari docs/PROJECTIONS.md da hujjatlashtirilgan, prognoz qiymatlari esa kuzatilgan qatorga hech qachon ulanmaydi.",
  "uz-Cyrl": "Қийматлар кузатилган маълумот эмас, тенденция прогнозидир; базавий йил, фаразлар, сценарийлар ва орқага текшириш хатолари docs/PROJECTIONS.md да ҳужжатлаштирилган, прогноз қийматлари эса кузатилган қаторга ҳеч қачон уланмайди.",
  "kaa": "Mánisler baqlanǵan maǵlıwmat emes, tendenciya prognozıdur; bazalıq jıl, boljawlar, scenariyler hám arqaǵa tekseriw qáteleri docs/PROJECTIONS.md da hújjetlestirilgen, prognoz mánisleri bolsa baqlanǵan qatarǵa hesh qashan jalǵanbaydı.",
  "ru": "Значения являются трендовым прогнозом, а не наблюдаемыми данными; базовый год, допущения, сценарии и ошибки обратного тестирования задокументированы в docs/PROJECTIONS.md, а прогнозные значения никогда не встраиваются в наблюдаемый ряд."},
}

CAVEATS = {
 "nominal": {
  "en": "Values are in current (nominal) prices; nominal growth is not real growth.",
  "uz-Latn": "Qiymatlar joriy (nominal) narxlarda; nominal o‘sish real o‘sish emas.",
  "uz-Cyrl": "Қийматлар жорий (номинал) нархларда; номинал ўсиш реал ўсиш эмас.",
  "kaa": "Mánisler házirgi (nominal) bahalarda; nominal ósiw real ósiw emes.",
  "ru": "Значения приведены в текущих (номинальных) ценах; номинальный рост не является реальным ростом."},
 "prev_year": {
  "en": "A value above 100 denotes growth relative to the previous year; a value below 100 denotes decline.",
  "uz-Latn": "100 dan yuqori qiymat oldingi yilga nisbatan o‘sishni, 100 dan past qiymat esa pasayishni bildiradi.",
  "uz-Cyrl": "100 дан юқори қиймат олдинги йилга нисбатан ўсишни, 100 дан паст қиймат эса пасайишни билдиради.",
  "kaa": "100 den joqarı mánis aldınǵı jılǵa salıstırǵanda ósiwdi, 100 den tómen mánis bolsa páseyiwdi bildiredi.",
  "ru": "Значение выше 100 означает рост по сравнению с предыдущим годом; значение ниже 100 — снижение."},
 "allocated": {
  "en": "Allocated funds are not executed expenditure; allocation, approval and execution are kept distinct.",
  "uz-Latn": "Ajratilgan mablag‘lar ijro etilgan xarajat emas; ajratish, tasdiqlash va ijro alohida saqlanadi.",
  "uz-Cyrl": "Ажратилган маблағлар ижро этилган харажат эмас; ажратиш, тасдиқлаш ва ижро алоҳида сақланади.",
  "kaa": "Ajıratılǵan qarjılar orınlanǵan qárejet emes; ajıratıw, tastıyıqlaw hám orınlaw bólek saqlanadı.",
  "ru": "Выделенные средства не являются исполненными расходами; выделение, утверждение и исполнение различаются."},
 "executed": {
  "en": "Execution means amounts actually received or spent; it is distinct from approved budget plans.",
  "uz-Latn": "Ijro amalda olingan yoki sarflangan summalarni bildiradi; u tasdiqlangan byudjet rejalaridan farq qiladi.",
  "uz-Cyrl": "Ижро амалда олинган ёки сарфланган суммаларни билдиради; у тасдиқланган бюджет режаларидан фарқ қилади.",
  "kaa": "Orınlaw ámelde alınǵan yaki sarplanǵan summalardı bildiredi; ol tastıyıqlanǵan byudjet rejelerinen parıq qıladı.",
  "ru": "Исполнение означает фактически полученные или потраченные суммы; оно отличается от утверждённых бюджетных планов."},
 "season": {
  "en": "The reference period is a participatory-budgeting season, not a calendar year; proposals, votes, winners and allocations are distinct stages.",
  "uz-Latn": "Hisobot davri kalendar yil emas, ishtirokchi byudjet mavsumidir; takliflar, ovozlar, g‘oliblar va ajratmalar alohida bosqichlardir.",
  "uz-Cyrl": "Ҳисобот даври календарь йил эмас, иштирокчи бюджет мавсумидир; таклифлар, овозлар, ғолиблар ва ажратмалар алоҳида босқичлардир.",
  "kaa": "Esabat dáwiri kalendar jıl emes, qatnasıwshı byudjet máwsimidur; usınıslar, dawıslar, jeńimpazlar hám ajıratpalar bólek basqıshlardur.",
  "ru": "Отчётный период — сезон инициативного бюджетирования, а не календарный год; предложения, голоса, победители и выделения являются разными стадиями."},
 "composite": {
  "en": "The score expresses relative position among districts, not welfare; equal domain weights are provisional pending Sobir’s decision, sensitivity rank ranges are published, and the component indicators must be read alongside the index, which does not replace them.",
  "uz-Latn": "Ball farovonlikni emas, tumanlar orasidagi nisbiy o‘rinni ifodalaydi; teng domen vaznlari Sobir qarorigacha vaqtinchalik, sezgirlik reyting oraliqlari e’lon qilingan va tarkibiy ko‘rsatkichlar indeks bilan birga o‘qilishi kerak, indeks ularni almashtirmaydi.",
  "uz-Cyrl": "Балл фаровонликни эмас, туманлар орасидаги нисбий ўринни ифодалайди; тенг домен вазнлари Собир қароригача вақтинчалик, сезгирлик рейтинг оралиқлари эълон қилинган ва таркибий кўрсаткичлар индекс билан бирга ўқилиши керак, индекс уларни алмаштирмайди.",
  "kaa": "Ball abadanlıqtı emes, rayonlar arasındaǵı salıstırmalı orındı bildiredi; teń domen salmaqları Sobir qararına shekem waqıtsha, sezgirlik reyting aralıqları járiyalanǵan hám quramlıq kórsetkishler indeks penen birge oqılıwı kerek, indeks olardı almastırmaydı.",
  "ru": "Балл выражает относительное положение среди районов, а не благосостояние; равные веса доменов являются предварительными до решения Собира, диапазоны рангов при чувствительности опубликованы, а компонентные показатели должны читаться вместе с индексом, который их не заменяет."},
 "inequality": {
  "en": "This measures inequality between districts (or regions), not household inequality; district averages conceal within-district distribution.",
  "uz-Latn": "Bu uy xo‘jaliklari tengsizligini emas, tumanlar (yoki hududlar) orasidagi tengsizlikni o‘lchaydi; tuman o‘rtachalari tuman ichidagi taqsimotni yashiradi.",
  "uz-Cyrl": "Бу уй хўжаликлари тенгсизлигини эмас, туманлар (ёки ҳудудлар) орасидаги тенгсизликни ўлчайди; туман ўртачалари туман ичидаги тақсимотни яширади.",
  "kaa": "Bul úy xojalıqları teńsizligin emes, rayonlar (yaki aymaqlar) arasındaǵı teńsizlikti ólsheydi; rayon ortashaları rayon ishindegi bólistiriwdi jasıradı.",
  "ru": "Это измеряет неравенство между районами (или регионами), а не неравенство домохозяйств; районные средние скрывают распределение внутри района."},
 "benchmark": {
  "en": "Rank 1 is the highest value among districts observed in the same year; missing values are not ranked, and for higher-is-worse indicators rank 1 is not the best position.",
  "uz-Latn": "1-reyting xuddi shu yilda kuzatilgan tumanlar orasidagi eng yuqori qiymatdir; yetishmayotgan qiymatlar reytinglanmaydi, yuqori qiymat yomonroq bo‘lgan ko‘rsatkichlarda esa 1-reyting eng yaxshi o‘rin emas.",
  "uz-Cyrl": "1-рейтинг худди шу йилда кузатилган туманлар орасидаги энг юқори қийматдир; етишмаётган қийматлар рейтингланмайди, юқори қиймат ёмонроқ бўлган кўрсаткичларда эса 1-рейтинг энг яхши ўрин эмас.",
  "kaa": "1-reyting sol jılı baqlanǵan rayonlar arasındaǵı eń joqarı mánisdur; jetispeytuǵın mánisler reytinglenbeydi, joqarı mánis jamanıraq bolǵan kórsetkishlerde bolsa 1-reyting eń jaqsı orın emes.",
  "ru": "Ранг 1 — самое высокое значение среди районов, наблюдавшихся в том же году; отсутствующие значения не ранжируются, а для показателей, где выше — хуже, ранг 1 не является лучшей позицией."},
 "mahalla": {
  "en": "The boundaries predate the 2025 mergers and are not official cadastral boundaries; Namangan city and Namangan district form one combined group of 168 mahallas, and the count is a navigation aid, not an official register count.",
  "uz-Latn": "Chegaralar 2025-yilgi birlashtirishlardan oldingi va rasmiy kadastr chegaralari emas; Namangan shahri va Namangan tumani 168 mahalladan iborat bitta birlashtirilgan guruhni tashkil etadi, son esa rasmiy reyestr soni emas, navigatsiya yordamidir.",
  "uz-Cyrl": "Чегаралар 2025-йилги бирлаштиришлардан олдинги ва расмий кадастр чегаралари эмас; Наманган шаҳри ва Наманган тумани 168 маҳалладан иборат битта бирлаштирилган гуруҳни ташкил этади, сон эса расмий реестр сони эмас, навигация ёрдамидир.",
  "kaa": "Shegaralar 2025-jılǵı birlestiriwlerden aldınǵı hám rásmiy kadastr shegaraları emes; Namangan qalası hám Namangan rayonı 168 máhálleden ibarat bir birlestirilgen topar quraydı, san bolsa rásmiy reestr sanı emes, navigaciya járdemidur.",
  "ru": "Границы предшествуют объединениям 2025 года и не являются официальными кадастровыми; город Наманган и Наманганский район образуют одну объединённую группу из 168 махаллей, а число является навигационной подсказкой, а не официальным реестровым числом."},
 "pm25": {
  "en": "Historical satellite-derived PM2.5 is not comparable with current Open-Meteo/CAMS values; the two series must not be spliced.",
  "uz-Latn": "Tarixiy sun’iy yo‘ldosh PM2.5 qiymatlari joriy Open-Meteo/CAMS qiymatlari bilan solishtirilmaydi; ikki qator ulanmasligi kerak.",
  "uz-Cyrl": "Тарихий сунъий йўлдош PM2.5 қийматлари жорий Open-Meteo/CAMS қийматлари билан солиштирилмайди; икки қатор уланмаслиги керак.",
  "kaa": "Tariyxıy jasalma joldas PM2.5 mánisleri házirgi Open-Meteo/CAMS mánisleri menen salıstırılmaydı; eki qatar jalǵanbaslıǵı kerek.",
  "ru": "Исторические спутниковые значения PM2.5 несопоставимы с текущими значениями Open-Meteo/CAMS; эти два ряда нельзя сращивать."},
}

# Unit phrase localisation (longest first). Tokens such as UZS/USD/%/°C stay.
UNIT_PHRASES = [
 ("billion UZS, current prices, allocated not executed, per season",
  {"uz-Latn": "mlrd so‘m, joriy narxlarda, ajratilgan (ijro emas), mavsumiga",
   "uz-Cyrl": "млрд сўм, жорий нархларда, ажратилган (ижро эмас), мавсумига",
   "kaa": "mlrd som, házirgi bahalarda, ajıratılǵan (orınlaw emes), máwsimine",
   "ru": "млрд сумов, в текущих ценах, выделено (не исполнение), за сезон"}),
 ("billion UZS, current prices, executed (budgetary central government)",
  {"uz-Latn": "mlrd so‘m, joriy narxlarda, ijro (byudjet markaziy hukumati)",
   "uz-Cyrl": "млрд сўм, жорий нархларда, ижро (бюджет марказий ҳукумати)",
   "kaa": "mlrd som, házirgi bahalarda, orınlaw (byudjet oraylıq húkimeti)",
   "ru": "млрд сумов, в текущих ценах, исполнение (бюджетное центральное правительство)"}),
 ("UZS per capita, current prices, allocated, 2026 season 1",
  {"uz-Latn": "jon boshiga so‘m, joriy narxlarda, ajratilgan, 2026-yil 1-mavsum",
   "uz-Cyrl": "жон бошига сўм, жорий нархларда, ажратилган, 2026-йил 1-мавсум",
   "kaa": "jan basına som, házirgi bahalarda, ajıratılǵan, 2026-jıl 1-máwsim",
   "ru": "сум на душу населения, в текущих ценах, выделено, сезон 1 2026 года"}),
 ("billion UZS, current prices, allocated, 2026 season 1",
  {"uz-Latn": "mlrd so‘m, joriy narxlarda, ajratilgan, 2026-yil 1-mavsum",
   "uz-Cyrl": "млрд сўм, жорий нархларда, ажратилган, 2026-йил 1-мавсум",
   "kaa": "mlrd som, házirgi bahalarda, ajıratılǵan, 2026-jıl 1-máwsim",
   "ru": "млрд сумов, в текущих ценах, выделено, сезон 1 2026 года"}),
 ("thousand UZS per capita, current prices, derived",
  {"uz-Latn": "jon boshiga ming so‘m, joriy narxlarda, hisoblangan",
   "uz-Cyrl": "жон бошига минг сўм, жорий нархларда, ҳисобланган",
   "kaa": "jan basına mıń som, házirgi bahalarda, esaplanǵan",
   "ru": "тысяч сумов на душу населения, в текущих ценах, расчётный"}),
 ("mahallas in Ochiq Mahalla boundary dataset",
  {"uz-Latn": "Ochiq Mahalla chegara ma’lumotlar to‘plamidagi mahallalar",
   "uz-Cyrl": "Ochiq Mahalla чегара маълумотлар тўпламидаги маҳаллалар",
   "kaa": "Ochiq Mahalla shegara maǵlıwmatlar toplamındaǵı máhálleler",
   "ru": "махалли в наборе границ Ochiq Mahalla"}),
 ("domain score 0-100 (percentile-based)",
  {"uz-Latn": "domen balli 0–100 (foizil asosida)", "uz-Cyrl": "домен бали 0–100 (фоизл асосида)",
   "kaa": "domen ballı 0–100 (procentil tiykarında)", "ru": "балл домена 0–100 (на основе перцентилей)"}),
 ("score 0-100 (percentile-based)",
  {"uz-Latn": "ball 0–100 (foizil asosida)", "uz-Cyrl": "балл 0–100 (фоизл асосида)",
   "kaa": "ball 0–100 (procentil tiykarında)", "ru": "балл 0–100 (на основе перцентилей)"}),
 ("index, national average = 100",
  {"uz-Latn": "indeks, milliy o‘rtacha = 100", "uz-Cyrl": "индекс, миллий ўртача = 100",
   "kaa": "indeks, milliy ortasha = 100", "ru": "индекс, среднее по стране = 100"}),
 ("people, projection — not observed",
  {"uz-Latn": "kishi, prognoz — kuzatilgan emas", "uz-Cyrl": "киши, прогноз — кузатилган эмас",
   "kaa": "adam, prognoz — baqlanǵan emes", "ru": "человек, прогноз — не наблюдение"}),
 ("rank range across scenarios",
  {"uz-Latn": "ssenariylar bo‘yicha reyting oralig‘i", "uz-Cyrl": "сценарийлар бўйича рейтинг оралиғи",
   "kaa": "scenariyler boyınsha reyting aralıǵı", "ru": "диапазон ранга по сценариям"}),
 ("rank (1 = highest score)",
  {"uz-Latn": "reyting (1 = eng yuqori ball)", "uz-Cyrl": "рейтинг (1 = энг юқори балл)",
   "kaa": "reyting (1 = eń joqarı ball)", "ru": "ранг (1 = высший балл)"}),
 ("rank (1 = highest)",
  {"uz-Latn": "reyting (1 = eng yuqori)", "uz-Cyrl": "рейтинг (1 = энг юқори)",
   "kaa": "reyting (1 = eń joqarı)", "ru": "ранг (1 = высшее значение)"}),
 ("same unit as indicator",
  {"uz-Latn": "ko‘rsatkich bilan bir xil birlik", "uz-Cyrl": "кўрсаткич билан бир хил бирлик",
   "kaa": "kórsetkish penen birdey birlik", "ru": "та же единица, что и у показателя"}),
 ("% of children aged 3–6, at year end",
  {"uz-Latn": "3–6 yoshli bolalarning %, yil oxiriga", "uz-Cyrl": "3–6 ёшли болаларнинг %, йил охирига",
   "kaa": "3–6 jaslı balalardıń %, jıl aqırına", "ru": "% детей 3–6 лет, на конец года"}),
 ("% of children under 1",
  {"uz-Latn": "1 yoshgacha bolalarning %", "uz-Cyrl": "1 ёшгача болаларнинг %",
   "kaa": "1 jasqa shekem balalardıń %", "ru": "% детей до 1 года"}),
 ("% of expenditure, derived",
  {"uz-Latn": "xarajatlarning %, hisoblangan", "uz-Cyrl": "харажатларнинг %, ҳисобланган",
   "kaa": "qárejetlerdiń %, esaplanǵan", "ru": "% расходов, расчётный"}),
 ("% of funds formed, derived",
  {"uz-Latn": "shakllangan mablag‘larning %, hisoblangan", "uz-Cyrl": "шаклланган маблағларнинг %, ҳисобланган",
   "kaa": "qáliplesken qarjılardıń %, esaplanǵan", "ru": "% сформированных средств, расчётный"}),
 ("% of previous year",
  {"uz-Latn": "oldingi yilga nisbatan %", "uz-Cyrl": "олдинги йилга нисбатан %",
   "kaa": "aldınǵı jılǵa salıstırǵanda %", "ru": "% к предыдущему году"}),
 ("thousand pupil places per year",
  {"uz-Latn": "yiliga ming o‘quvchi o‘rni", "uz-Cyrl": "йилига минг ўқувчи ўрни",
   "kaa": "jılına mıń oqıwshı ornı", "ru": "тысяч ученических мест в год"}),
 ("visits per shift per year",
  {"uz-Latn": "yiliga smenada tashriflar", "uz-Cyrl": "йилига сменада ташрифлар",
   "kaa": "jılına smenada kelip-ketiwler", "ru": "посещений в смену в год"}),
 ("billion UZS, current prices, per season",
  {"uz-Latn": "mlrd so‘m, joriy narxlarda, mavsumiga", "uz-Cyrl": "млрд сўм, жорий нархларда, мавсумига",
   "kaa": "mlrd som, házirgi bahalarda, máwsimine", "ru": "млрд сумов, в текущих ценах, за сезон"}),
 ("billion UZS, current prices, executed",
  {"uz-Latn": "mlrd so‘m, joriy narxlarda, ijro", "uz-Cyrl": "млрд сўм, жорий нархларда, ижро",
   "kaa": "mlrd som, házirgi bahalarda, orınlaw", "ru": "млрд сумов, в текущих ценах, исполнение"}),
 ("billion UZS, current prices",
  {"uz-Latn": "mlrd so‘m, joriy narxlarda", "uz-Cyrl": "млрд сўм, жорий нархларда",
   "kaa": "mlrd som, házirgi bahalarda", "ru": "млрд сумов, в текущих ценах"}),
 ("thousand UZS, actual prices",
  {"uz-Latn": "ming so‘m, amaldagi narxlarda", "uz-Cyrl": "минг сўм, амалдаги нархларда",
   "kaa": "mıń som, ámeldegi bahalarda", "ru": "тысяч сумов, в фактических ценах"}),
 ("thousand UZS, current prices",
  {"uz-Latn": "ming so‘m, joriy narxlarda", "uz-Cyrl": "минг сўм, жорий нархларда",
   "kaa": "mıń som, házirgi bahalarda", "ru": "тысяч сумов, в текущих ценах"}),
 ("million cubic meters",
  {"uz-Latn": "mln kub metr", "uz-Cyrl": "млн куб метр", "kaa": "mln kub metr", "ru": "млн кубометров"}),
 ("thousand cubic meters",
  {"uz-Latn": "ming kub metr", "uz-Cyrl": "минг куб метр", "kaa": "mıń kub metr", "ru": "тысяч кубометров"}),
 ("thousand hectares",
  {"uz-Latn": "ming gektar", "uz-Cyrl": "минг гектар", "kaa": "mıń gektar", "ru": "тысяч гектаров"}),
 ("thousand persons",
  {"uz-Latn": "ming kishi", "uz-Cyrl": "минг киши", "kaa": "mıń adam", "ru": "тысяч человек"}),
 ("thousand tons",
  {"uz-Latn": "ming tonna", "uz-Cyrl": "минг тонна", "kaa": "mıń tonna", "ru": "тысяч тонн"}),
 ("thousand units",
  {"uz-Latn": "ming birlik", "uz-Cyrl": "минг бирлик", "kaa": "mıń birlik", "ru": "тысяч единиц"}),
 ("thousand sq m",
  {"uz-Latn": "ming m²", "uz-Cyrl": "минг м²", "kaa": "mıń m²", "ru": "тысяч м²"}),
 ("sq m, at year end",
  {"uz-Latn": "m², yil oxiriga", "uz-Cyrl": "м², йил охирига", "kaa": "m², jıl aqırına", "ru": "м², на конец года"}),
 ("units, at 1 January",
  {"uz-Latn": "birlik, 1-yanvar holatiga", "uz-Cyrl": "бирлик, 1-январ ҳолатига",
   "kaa": "birlik, 1-yanvar jaǵdayına", "ru": "единиц, на 1 января"}),
 ("units, at year end",
  {"uz-Latn": "birlik, yil oxiriga", "uz-Cyrl": "бирлик, йил охирига",
   "kaa": "birlik, jıl aqırına", "ru": "единиц, на конец года"}),
 ("units per year",
  {"uz-Latn": "yiliga birlik", "uz-Cyrl": "йилига бирлик", "kaa": "jılına birlik", "ru": "единиц в год"}),
 ("beds per year",
  {"uz-Latn": "yiliga o‘rin (koyka)", "uz-Cyrl": "йилига ўрин (койка)", "kaa": "jılına orın (koyka)", "ru": "коек в год"}),
 ("km per year",
  {"uz-Latn": "yiliga km", "uz-Cyrl": "йилига км", "kaa": "jılına km", "ru": "км в год"}),
 ("proposals per season",
  {"uz-Latn": "mavsumiga takliflar", "uz-Cyrl": "мавсумига таклифлар", "kaa": "máwsimine usınıslar", "ru": "предложений за сезон"}),
 ("projects per season",
  {"uz-Latn": "mavsumiga loyihalar", "uz-Cyrl": "мавсумига лойиҳалар", "kaa": "máwsimine joybarlar", "ru": "проектов за сезон"}),
 ("per 100,000 population",
  {"uz-Latn": "100 000 aholiga", "uz-Cyrl": "100 000 аҳолига", "kaa": "100 000 xalıqqa", "ru": "на 100 000 населения"}),
 ("per 10,000 population",
  {"uz-Latn": "10 000 aholiga", "uz-Cyrl": "10 000 аҳолига", "kaa": "10 000 xalıqqa", "ru": "на 10 000 населения"}),
 ("per 10,000",
  {"uz-Latn": "10 000 ga", "uz-Cyrl": "10 000 га", "kaa": "10 000 ǵa", "ru": "на 10 000"}),
 ("per 1,000",
  {"uz-Latn": "1 000 ga", "uz-Cyrl": "1 000 га", "kaa": "1 000 ǵa", "ru": "на 1 000"}),
 ("percentage points",
  {"uz-Latn": "foiz punktlari", "uz-Cyrl": "фоиз пунктлари", "kaa": "procent punktleri", "ru": "процентные пункты"}),
 ("percentile 0-100",
  {"uz-Latn": "foizil 0–100", "uz-Cyrl": "фоизл 0–100", "kaa": "procentil 0–100", "ru": "перцентиль 0–100"}),
 ("dimensionless",
  {"uz-Latn": "o‘lchamsiz", "uz-Cyrl": "ўлчамсиз", "kaa": "ólshemsiz", "ru": "безразмерная величина"}),
 ("million USD",
  {"uz-Latn": "mln AQSh dollari", "uz-Cyrl": "млн АҚШ доллари", "kaa": "mln AQSh dolları", "ru": "млн долларов США"}),
 ("facilities",
  {"uz-Latn": "muassasalar", "uz-Cyrl": "муассасалар", "kaa": "mákemeler", "ru": "учреждения"}),
 ("people",
  {"uz-Latn": "kishi", "uz-Cyrl": "киши", "kaa": "adam", "ru": "человек"}),
 ("tonne",
  {"uz-Latn": "tonna", "uz-Cyrl": "тонна", "kaa": "tonna", "ru": "тонн"}),
 ("units",
  {"uz-Latn": "birlik", "uz-Cyrl": "бирлик", "kaa": "birlik", "ru": "единиц"}),
 ("mm/year",
  {"uz-Latn": "mm/yil", "uz-Cyrl": "мм/йил", "kaa": "mm/jıl", "ru": "мм/год"}),
]

NOMINAL_IDS = {"wage", "retail_pc", "services_pc"}


def localise_unit(unit, lang):
    if lang == "en":
        return unit
    for en, trans in UNIT_PHRASES:
        if unit == en:
            return trans[lang]
    return unit  # %, UZS, USD, °C, µg/m³ and similar symbols


def caveat_keys(ind):
    iid, unit = ind["indicator_id"], ind["unit"]
    keys = []
    if "current prices" in unit or "actual prices" in unit or iid in NOMINAL_IDS:
        keys.append("nominal")
    if "% of previous year" in unit:
        keys.append("prev_year")
    if iid.startswith("openbudget_"):
        keys.append("season")
        if "allocated" in unit or "funds" in iid or "winning_value" in iid:
            keys.append("allocated")
    if "executed" in unit and "not executed" not in unit:
        keys.append("executed")
    if iid.startswith("composite_"):
        keys.append("composite")
    if iid.startswith("inequality_"):
        keys.append("inequality")
    if iid.startswith("benchmark_"):
        keys.append("benchmark")
    if iid == "mahalla_count":
        keys.append("mahalla")
    if iid in ("pm25_exposure_population_weighted", "pm25_current"):
        keys.append("pm25")
    return keys


def definition(ind, lang):
    parts = [FIRST[lang].format(label=ind["labels"][lang],
                                 geo=GEO[ind["spatial_support"]][lang],
                                 unit=localise_unit(ind["unit"], lang)),
             QUALITY[ind["quality_flag"]][lang]]
    parts += [CAVEATS[k][lang] for k in caveat_keys(ind)]
    return " ".join(parts)


def main():
    reg = json.loads(REG.read_text(encoding="utf-8"))
    for ind in reg["indicators"]:
        ind["definition"] = {lang: definition(ind, lang) for lang in LANGS}
        ind["definition_status"] = STATUS
    REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(f"definitions drafted for {len(reg['indicators'])} indicators "
          f"in {len(LANGS)} languages")


if __name__ == "__main__":
    main()
