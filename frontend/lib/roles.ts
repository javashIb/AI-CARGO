/**
 * What each kind of user sees.
 *
 * A driver and a cargo owner use this platform for opposite reasons. The driver
 * is looking for work and reporting progress; the owner is spending money and
 * watching where their cargo is. Showing them the same screens makes both
 * experiences worse, so navigation, labels and dashboard KPIs are all derived
 * from role here rather than sprinkled through components.
 */

import type { Locale } from "@/lib/i18n";

export type Role =
  | "SHIPPER"
  | "CARRIER"
  | "BUYER"
  | "SELLER"
  | "ADMIN"
  | "LOGISTICIAN";

export type NavIcon =
  | "dashboard"
  | "loads"
  | "jobs"
  | "tracking"
  | "map"
  | "trade"
  | "impact"
  | "verify";

export interface NavItem {
  href: string;
  icon: NavIcon;
  label: Record<Locale, string>;
}

const L = {
  dashboard: { uz: "Boshqaruv", ru: "Панель", en: "Dashboard" },
  findWork: { uz: "Ish topish", ru: "Найти работу", en: "Find work" },
  myJobs: { uz: "Mening reyslarim", ru: "Мои рейсы", en: "My jobs" },
  myLoads: { uz: "Mening yuklarim", ru: "Мои грузы", en: "My loads" },
  tracking: { uz: "Kuzatuv", ru: "Отслеживание", en: "Tracking" },
  map: { uz: "Xarita", ru: "Карта", en: "Map" },
  trade: { uz: "Savdo", ru: "Торговля", en: "Trade" },
  impact: { uz: "Natija", ru: "Результат", en: "Impact" },
  allLoads: { uz: "Barcha yuklar", ru: "Все грузы", en: "All loads" },
  verify: { uz: "Tekshiruv", ru: "Проверка", en: "Verification" },
  fleet: { uz: "Transportlar", ru: "Транспорт", en: "Vehicles" },
} as const;

/**
 * Priority order when a user holds several roles. Carrier wins over shipper
 * because a driver's view is the more specialised one — a dispatcher who also
 * ships can switch, but a driver shown a shipper dashboard is simply lost.
 */
const PRIORITY: Role[] = [
  "CARRIER",
  "SHIPPER",
  "LOGISTICIAN",
  "BUYER",
  "SELLER",
  "ADMIN",
];

export function primaryRole(roles: string[]): Role {
  for (const role of PRIORITY) {
    if (roles.includes(role)) return role;
  }
  return "SHIPPER";
}

export function navFor(role: Role): NavItem[] {
  switch (role) {
    case "CARRIER":
      return [
        { href: "/dashboard", icon: "dashboard", label: L.dashboard },
        { href: "/loads", icon: "loads", label: L.findWork },
        { href: "/trips", icon: "jobs", label: L.myJobs },
        { href: "/map", icon: "map", label: L.map },
        { href: "/impact", icon: "impact", label: L.impact },
      ];

    case "BUYER":
      return [
        { href: "/dashboard", icon: "dashboard", label: L.dashboard },
        { href: "/trade", icon: "trade", label: L.trade },
        { href: "/trips", icon: "tracking", label: L.tracking },
        { href: "/impact", icon: "impact", label: L.impact },
      ];

    case "SELLER":
      return [
        { href: "/dashboard", icon: "dashboard", label: L.dashboard },
        { href: "/trade", icon: "trade", label: L.trade },
        { href: "/impact", icon: "impact", label: L.impact },
      ];

    // A logistician brokers other people's freight: they see the whole market
    // from both sides, but own no trucks and post no loads of their own.
    case "LOGISTICIAN":
      return [
        { href: "/dashboard", icon: "dashboard", label: L.dashboard },
        { href: "/loads", icon: "loads", label: L.allLoads },
        { href: "/map", icon: "map", label: L.fleet },
        { href: "/trips", icon: "tracking", label: L.tracking },
        { href: "/impact", icon: "impact", label: L.impact },
      ];

    case "ADMIN":
      return [
        { href: "/dashboard", icon: "dashboard", label: L.dashboard },
        { href: "/admin", icon: "verify", label: L.verify },
        { href: "/loads", icon: "loads", label: L.allLoads },
        { href: "/trips", icon: "tracking", label: L.tracking },
        { href: "/map", icon: "map", label: L.map },
        { href: "/trade", icon: "trade", label: L.trade },
        { href: "/impact", icon: "impact", label: L.impact },
      ];

    case "SHIPPER":
    default:
      return [
        { href: "/dashboard", icon: "dashboard", label: L.dashboard },
        { href: "/loads", icon: "loads", label: L.myLoads },
        { href: "/trips", icon: "tracking", label: L.tracking },
        { href: "/trade", icon: "trade", label: L.trade },
        { href: "/impact", icon: "impact", label: L.impact },
      ];
  }
}

/** Which side of a trip this role is on — drives the /trips query scope. */
export function tripScopeFor(role: Role): "carrier" | "shipper" | "any" {
  if (role === "CARRIER") return "carrier";
  if (role === "SHIPPER") return "shipper";
  return "any";
}

export const ROLE_LABEL: Record<Role, Record<Locale, string>> = {
  SHIPPER: { uz: "Yuk egasi", ru: "Грузовладелец", en: "Shipper" },
  CARRIER: { uz: "Tashuvchi", ru: "Перевозчик", en: "Carrier" },
  BUYER: { uz: "Xaridor", ru: "Покупатель", en: "Buyer" },
  SELLER: { uz: "Sotuvchi", ru: "Продавец", en: "Seller" },
  ADMIN: { uz: "Administrator", ru: "Администратор", en: "Admin" },
  LOGISTICIAN: { uz: "Logist", ru: "Логист", en: "Logistician" },
};

/** Seeded personas, for the on-stage role switcher (CLAUDE.md §P7). */
export const DEMO_PERSONAS: { role: Role; phone: string }[] = [
  { role: "SHIPPER", phone: "+998901111111" },
  { role: "CARRIER", phone: "+998902222222" },
  { role: "BUYER", phone: "+998903333333" },
  { role: "ADMIN", phone: "+998904444444" },
];
