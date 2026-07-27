/**
 * Flat-dictionary i18n (CLAUDE.md §1 cut list — no i18n framework).
 *
 * Uzbek is the default because the judges are Uzbek. Russian and English are
 * there because the room will contain both.
 */

export type Locale = "uz" | "ru" | "en";

export const LOCALES: readonly Locale[] = ["uz", "ru", "en"] as const;
export const DEFAULT_LOCALE: Locale = "uz";

export const LOCALE_LABELS: Record<Locale, string> = {
  uz: "O'zbek",
  ru: "Русский",
  en: "English",
};

type Dictionary = Record<string, string>;

const uz: Dictionary = {
  "brand.tagline": "Yuk + Sun'iy intellekt",
  "nav.dashboard": "Boshqaruv",
  "nav.loads": "Yuklar",
  "nav.map": "Xarita",
  "nav.trade": "Savdo",
  "nav.impact": "Natija",
  "nav.logout": "Chiqish",

  "hero.headline": "O'zbekiston yuk mashinalari kilometrlarining 40% ini bo'sh bosib o'tadi.",
  "hero.sub":
    "YUKAI har bir yukni allaqachon o'sha yo'nalishda ketayotgan yuk mashinasiga moslashtiradi. Bo'sh qaytish — to'langan reysga aylanadi.",
  "hero.cta.demo": "Demoni ochish",
  "hero.cta.watch": "Moslashtirishni ko'rish",

  "problem.title": "Muammo yo'lda ko'rinadi",
  "problem.body":
    "Toshkentga yuk tashigan mashina Buxoroga bo'sh qaytadi. Yoqilg'i yonadi, haydovchi pul topmaydi, yo'l band bo'ladi.",
  "problem.live": "Hozir platformada bo'sh qaytayotgan mashinalar",

  "how.title": "Uch qatlamli moslashtirish",
  "how.layer1.title": "Qattiq cheklovlar",
  "how.layer1.body":
    "PostGIS bazada sig'im, tip, ruxsatnoma, harorat va vaqt bo'yicha minglab mashinadan o'nlab nomzod qoladi.",
  "how.layer2.title": "Tushuntiriladigan baholash",
  "how.layer2.body":
    "Olti mezon, har biri o'z hissasi bilan. Hech qachon qora quti raqami emas — har bir moslik o'zini izohlaydi.",
  "how.layer3.title": "Global optimallashtirish",
  "how.layer3.body":
    "Butun park bir vaqtda taqsimlanadi. Ochko'z tanlov emas — Vengriya algoritmi bilan eng yaxshi umumiy natija.",

  "trade.title": "Bitta narx. Mol va yetkazib berish birga.",
  "trade.body":
    "Xaridor nima kerakligini aytadi — platforma sotuvchini ham, mashinani ham topib, yakuniy narxni bitta qatorda beradi.",

  "stats.vehicles": "Mashinalar",
  "stats.carriers": "Tashuvchilar",
  "stats.openLoads": "Ochiq yuklar",
  "stats.emptyKmSaved": "Tejalgan bo'sh km",
  "stats.co2Saved": "Oldi olingan CO₂",
  "stats.emptyNow": "Hozir bo'sh qaytmoqda",

  "login.title": "Kirish",
  "login.phone": "Telefon raqami",
  "login.phoneHint": "+998 90 123 45 67",
  "login.sendCode": "Kod yuborish",
  "login.code": "Tasdiqlash kodi",
  "login.codeHint": "Telefoningizga yuborilgan 6 xonali kod",
  "login.verify": "Tasdiqlash",
  "login.back": "Orqaga",
  "login.demoNote": "Demo rejimi: kod 000000",
  "login.demoAs": "Demo sifatida kirish",
  "login.asShipper": "Yuk egasi",
  "login.asCarrier": "Tashuvchi",
  "login.asBuyer": "Xaridor",

  "match.title": "AI mosliklari",
  "match.analyzed": "{count} ta mashina {ms} ms da tahlil qilindi",
  "match.findMatches": "AI mosliklarini topish",
  "match.stage.filtering": "Filtrlash",
  "match.stage.scoring": "Baholash",
  "match.stage.optimizing": "Optimallashtirish",
  "match.deadhead": "Bo'sh yo'l",
  "match.eta": "Yetib boradi",
  "match.price": "Taklif narxi",
  "match.savesEmpty": "{km} km bo'sh yo'l tejaladi",
  "match.request": "So'rov yuborish",
  "match.empty": "Bu yuk uchun hali moslik yo'q",
  "match.score": "Umumiy ball",

  "score.proximity": "Yaqinlik",
  "score.backhaul": "Qaytish yuki",
  "score.price_fit": "Narx mosligi",
  "score.reliability": "Ishonchlilik",
  "score.capacity_fit": "Sig'im mosligi",
  "score.cargo_affinity": "Yuk tajribasi",

  "impact.title": "Natija",
  "impact.optimizeFleet": "Parkni optimallashtirish",
  "impact.greedy": "Oddiy taqsimot",
  "impact.optimized": "Optimallashtirilgan",
  "impact.improvement": "Yaxshilanish",

  "common.loading": "Yuklanmoqda",
  "common.error": "Xatolik yuz berdi",
  "common.retry": "Qayta urinish",
  "common.km": "km",
  "common.from": "dan",
  "common.to": "ga",
};

const ru: Dictionary = {
  "brand.tagline": "Груз + Искусственный интеллект",
  "nav.dashboard": "Панель",
  "nav.loads": "Грузы",
  "nav.map": "Карта",
  "nav.trade": "Торговля",
  "nav.impact": "Результат",
  "nav.logout": "Выйти",

  "hero.headline": "Грузовики Узбекистана проезжают 40% километров пустыми.",
  "hero.sub":
    "YUKAI подбирает каждому грузу машину, которая и так едет в ту сторону. Пустой обратный путь становится оплаченным рейсом.",
  "hero.cta.demo": "Открыть демо",
  "hero.cta.watch": "Посмотреть подбор",

  "problem.title": "Проблема видна на дороге",
  "problem.body":
    "Машина привезла груз в Ташкент и возвращается в Бухару пустой. Горит топливо, водитель не зарабатывает, дорога занята.",
  "problem.live": "Сейчас возвращаются пустыми",

  "how.title": "Три слоя подбора",
  "how.layer1.title": "Жёсткие ограничения",
  "how.layer1.body":
    "PostGIS отбирает по грузоподъёмности, типу, допускам, температуре и времени — из тысяч машин остаются десятки.",
  "how.layer2.title": "Объяснимая оценка",
  "how.layer2.body":
    "Шесть критериев, каждый со своим вкладом. Никогда не число из чёрного ящика — каждое совпадение объясняет себя.",
  "how.layer3.title": "Глобальная оптимизация",
  "how.layer3.body":
    "Весь парк распределяется разом. Не жадный выбор, а венгерский алгоритм и лучший общий результат.",

  "trade.title": "Одна цена. Товар и доставка вместе.",
  "trade.body":
    "Покупатель говорит, что нужно — платформа находит и продавца, и машину, и даёт итоговую цену одной строкой.",

  "stats.vehicles": "Машины",
  "stats.carriers": "Перевозчики",
  "stats.openLoads": "Открытые грузы",
  "stats.emptyKmSaved": "Сэкономлено пустых км",
  "stats.co2Saved": "Предотвращено CO₂",
  "stats.emptyNow": "Пустых сейчас",

  "login.title": "Вход",
  "login.phone": "Номер телефона",
  "login.phoneHint": "+998 90 123 45 67",
  "login.sendCode": "Отправить код",
  "login.code": "Код подтверждения",
  "login.codeHint": "6-значный код из SMS",
  "login.verify": "Подтвердить",
  "login.back": "Назад",
  "login.demoNote": "Демо-режим: код 000000",
  "login.demoAs": "Войти как демо",
  "login.asShipper": "Грузовладелец",
  "login.asCarrier": "Перевозчик",
  "login.asBuyer": "Покупатель",

  "match.title": "AI-подборы",
  "match.analyzed": "Проанализировано {count} машин за {ms} мс",
  "match.findMatches": "Найти AI-подборы",
  "match.stage.filtering": "Фильтрация",
  "match.stage.scoring": "Оценка",
  "match.stage.optimizing": "Оптимизация",
  "match.deadhead": "Порожний пробег",
  "match.eta": "Прибытие",
  "match.price": "Предлагаемая цена",
  "match.savesEmpty": "Экономит {km} км порожнего пробега",
  "match.request": "Отправить запрос",
  "match.empty": "Для этого груза пока нет подборов",
  "match.score": "Общий балл",

  "score.proximity": "Близость",
  "score.backhaul": "Обратная загрузка",
  "score.price_fit": "Соответствие цене",
  "score.reliability": "Надёжность",
  "score.capacity_fit": "Загрузка машины",
  "score.cargo_affinity": "Опыт с грузом",

  "impact.title": "Результат",
  "impact.optimizeFleet": "Оптимизировать парк",
  "impact.greedy": "Обычное распределение",
  "impact.optimized": "Оптимизировано",
  "impact.improvement": "Улучшение",

  "common.loading": "Загрузка",
  "common.error": "Произошла ошибка",
  "common.retry": "Повторить",
  "common.km": "км",
  "common.from": "из",
  "common.to": "в",
};

const en: Dictionary = {
  "brand.tagline": "Freight + AI",
  "nav.dashboard": "Dashboard",
  "nav.loads": "Loads",
  "nav.map": "Map",
  "nav.trade": "Trade",
  "nav.impact": "Impact",
  "nav.logout": "Log out",

  "hero.headline": "Uzbekistan's trucks drive 40% of their kilometres empty.",
  "hero.sub":
    "YUKAI matches every load to a truck already heading that way. The empty return leg becomes a paid one.",
  "hero.cta.demo": "Enter demo",
  "hero.cta.watch": "Watch a match",

  "problem.title": "The problem is visible on the road",
  "problem.body":
    "A truck delivers into Tashkent and drives back to Bukhara empty. Fuel burns, the driver earns nothing, the road is occupied.",
  "problem.live": "Trucks returning empty right now",

  "how.title": "Three layers of matching",
  "how.layer1.title": "Hard constraints",
  "how.layer1.body":
    "PostGIS filters on capacity, trailer type, permits, temperature and timing — thousands of trucks become dozens of candidates.",
  "how.layer2.title": "Explainable scoring",
  "how.layer2.body":
    "Six components, each with its own contribution. Never a black-box number — every match explains itself.",
  "how.layer3.title": "Global optimisation",
  "how.layer3.body":
    "The whole fleet is allocated at once. Not a greedy pick, but the Hungarian algorithm and the best total outcome.",

  "trade.title": "One quote. Goods and delivery, matched together.",
  "trade.body":
    "The buyer says what they need — the platform finds both the seller and the truck, and prices it as a single landed cost.",

  "stats.vehicles": "Vehicles",
  "stats.carriers": "Carriers",
  "stats.openLoads": "Open loads",
  "stats.emptyKmSaved": "Empty km eliminated",
  "stats.co2Saved": "CO₂ avoided",
  "stats.emptyNow": "Returning empty now",

  "login.title": "Sign in",
  "login.phone": "Phone number",
  "login.phoneHint": "+998 90 123 45 67",
  "login.sendCode": "Send code",
  "login.code": "Verification code",
  "login.codeHint": "The 6-digit code sent to your phone",
  "login.verify": "Verify",
  "login.back": "Back",
  "login.demoNote": "Demo mode: the code is 000000",
  "login.demoAs": "Enter as demo user",
  "login.asShipper": "Shipper",
  "login.asCarrier": "Carrier",
  "login.asBuyer": "Buyer",

  "match.title": "AI matches",
  "match.analyzed": "AI analysed {count} vehicles in {ms} ms",
  "match.findMatches": "Find AI matches",
  "match.stage.filtering": "Filtering",
  "match.stage.scoring": "Scoring",
  "match.stage.optimizing": "Optimising",
  "match.deadhead": "Deadhead",
  "match.eta": "Arrives",
  "match.price": "Suggested price",
  "match.savesEmpty": "Saves {km} empty km",
  "match.request": "Send request",
  "match.empty": "No matches for this load yet",
  "match.score": "Total score",

  "score.proximity": "Proximity",
  "score.backhaul": "Backhaul",
  "score.price_fit": "Price fit",
  "score.reliability": "Reliability",
  "score.capacity_fit": "Capacity fit",
  "score.cargo_affinity": "Cargo experience",

  "impact.title": "Impact",
  "impact.optimizeFleet": "Optimise fleet",
  "impact.greedy": "Greedy allocation",
  "impact.optimized": "Optimised",
  "impact.improvement": "Improvement",

  "common.loading": "Loading",
  "common.error": "Something went wrong",
  "common.retry": "Retry",
  "common.km": "km",
  "common.from": "from",
  "common.to": "to",
};

const DICTIONARIES: Record<Locale, Dictionary> = { uz, ru, en };

/** Look up a key, interpolating `{name}` placeholders. Falls back to the key. */
export function t(
  locale: Locale,
  key: string,
  vars?: Record<string, string | number>,
): string {
  const template = DICTIONARIES[locale][key] ?? DICTIONARIES.en[key] ?? key;
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (whole, name: string) =>
    name in vars ? String(vars[name]) : whole,
  );
}

/* -------------------------------------------------------------------------- */
/* explanation chips                                                          */
/* -------------------------------------------------------------------------- */

const CARGO_TYPE_LABELS: Record<Locale, Record<string, string>> = {
  uz: {
    GENERAL: "umumiy yuk", PERISHABLE: "tez buziluvchi", FRAGILE: "mo'rt",
    HAZARDOUS: "xavfli", BULK: "sochma", LIQUID: "suyuq",
    OVERSIZED: "gabaritdan katta", LIVESTOCK: "tirik mol",
  },
  ru: {
    GENERAL: "общий груз", PERISHABLE: "скоропортящийся", FRAGILE: "хрупкий",
    HAZARDOUS: "опасный", BULK: "навалочный", LIQUID: "наливной",
    OVERSIZED: "негабаритный", LIVESTOCK: "скот",
  },
  en: {
    GENERAL: "general cargo", PERISHABLE: "perishable", FRAGILE: "fragile",
    HAZARDOUS: "hazardous", BULK: "bulk", LIQUID: "liquid",
    OVERSIZED: "oversized", LIVESTOCK: "livestock",
  },
};

export interface ReasonChip {
  /** The rendered sentence. */
  label: string;
  /** Backhaul chips get the emerald glow treatment (CLAUDE.md §9). */
  emphasis: "backhaul" | "normal";
}

/**
 * Turn an engine reason key into a human sentence.
 *
 * Keys carry their numbers inline (`BACKHAUL_ELIMINATES_240KM`), so this parses
 * the pattern rather than looking up a fixed string. An unrecognised key is
 * shown as readable words rather than swallowed — silently dropping a reason
 * would undermine the explainability the engine exists to provide.
 */
export function translateReason(key: string, locale: Locale): ReasonChip {
  let match: RegExpMatchArray | null;

  if ((match = key.match(/^BACKHAUL_ELIMINATES_(\d+)KM$/))) {
    const km = match[1] ?? "0";
    return {
      emphasis: "backhaul",
      label: {
        uz: `${km} km bo'sh yo'lni yo'q qiladi`,
        ru: `Убирает ${km} км порожнего пробега`,
        en: `Eliminates ${km} empty km`,
      }[locale],
    };
  }

  if (key === "ALREADY_RETURNING_EMPTY") {
    return {
      emphasis: "backhaul",
      label: {
        uz: "Allaqachon bo'sh qaytmoqda",
        ru: "Уже возвращается пустым",
        en: "Already returning empty",
      }[locale],
    };
  }

  if ((match = key.match(/^NEARBY_(\d+)KM$/))) {
    const km = match[1] ?? "0";
    return {
      emphasis: "normal",
      label: {
        uz: `Olish nuqtasidan ${km} km`,
        ru: `${km} км от точки загрузки`,
        en: `${km} km from pickup`,
      }[locale],
    };
  }

  if (key === "WITHIN_BUDGET") {
    return {
      emphasis: "normal",
      label: { uz: "Byudjet ichida", ru: "В рамках бюджета", en: "Within budget" }[locale],
    };
  }

  if ((match = key.match(/^UNDER_BUDGET_BY_(\d+)$/))) {
    const pct = match[1] ?? "0";
    return {
      emphasis: "normal",
      label: {
        uz: `Byudjetdan ${pct}% arzon`,
        ru: `На ${pct}% дешевле бюджета`,
        en: `${pct}% under budget`,
      }[locale],
    };
  }

  if (key === "TOP_RATED_CARRIER") {
    return {
      emphasis: "normal",
      label: {
        uz: "Yuqori reytingli tashuvchi",
        ru: "Перевозчик с высоким рейтингом",
        en: "Top-rated carrier",
      }[locale],
    };
  }

  if ((match = key.match(/^(\d+)_PERCENT_UTILIZATION$/))) {
    const pct = match[1] ?? "0";
    return {
      emphasis: "normal",
      label: {
        uz: `Mashina ${pct}% to'ladi`,
        ru: `Загрузка машины ${pct}%`,
        en: `${pct}% truck utilisation`,
      }[locale],
    };
  }

  if ((match = key.match(/^EXPERIENCED_WITH_(.+)$/))) {
    const raw = match[1] ?? "";
    const cargo = CARGO_TYPE_LABELS[locale][raw] ?? raw.toLowerCase();
    return {
      emphasis: "normal",
      label: {
        uz: `${cargo} bo'yicha tajribali`,
        ru: `Опыт: ${cargo}`,
        en: `Experienced with ${cargo}`,
      }[locale],
    };
  }

  if ((match = key.match(/^ARRIVES_(\d+)H_EARLY$/))) {
    const hours = match[1] ?? "0";
    return {
      emphasis: "normal",
      label: {
        uz: `${hours} soat oldin yetib boradi`,
        ru: `Прибудет на ${hours} ч раньше`,
        en: `Arrives ${hours}h early`,
      }[locale],
    };
  }

  if (key === "MEETS_ALL_REQUIREMENTS") {
    return {
      emphasis: "normal",
      label: {
        uz: "Barcha talablarga javob beradi",
        ru: "Соответствует всем требованиям",
        en: "Meets all requirements",
      }[locale],
    };
  }

  return { emphasis: "normal", label: key.replace(/_/g, " ").toLowerCase() };
}

/** Component key -> localised label for the score breakdown bars. */
export function scoreLabel(component: string, locale: Locale): string {
  return t(locale, `score.${component}`);
}
