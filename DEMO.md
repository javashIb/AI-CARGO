# DEMO.md — the five-minute run of show

Every step has a click path, a spoken line, a timing, and a fallback. Rehearse
against the production URL, not localhost.

**Before you start**

```bash
curl -X POST https://yukai.uz/api/v1/demo/reset          # clean data
docker compose -f docker-compose.prod.yml --profile demo up -d simulator
```

Open these tabs in order, all logged out:

1. `https://yukai.uz`
2. `https://yukai.uz/map`
3. `https://yukai.uz/impact`

---

## 0:00 — 0:30 · Landing

**Click:** nothing. The page is already open.

> "O'zbekiston yuk mashinalari kilometrlarining qirq foizini bo'sh bosib
> o'tadi. Toshkentga yuk keltirgan mashina Buxoroga bo'sh qaytadi — yoqilg'i
> yonadi, haydovchi pul topmaydi."
>
> *(Uzbekistan's trucks drive forty percent of their kilometres empty. A truck
> that delivers into Tashkent returns to Bukhara with nothing.)*

Scroll once. The trucks in the hero turn from amber to green as you scroll —
that is the product, stated before a single screen is opened.

**Fallback:** if WebGL is unavailable the hero renders as plain text and the
page still reads correctly. Keep talking.

---

## 0:30 — 1:15 · Post a load

**Click:** `Demoni ochish` → lands on the dashboard as Javohir Ibragimov
(shipper) → `Yuklar` → `Yuk joylashtirish`.

The form is pre-filled with the demo load: **Toshkent → Buxoro, 18 tonna paxta**.

> "Yuk egasi sifatida kirdim. Paxta — o'n sakkiz tonna, Toshkentdan Buxoroga.
> Masofa avtomatik hisoblanadi: 615 kilometr."

**Click:** `Joylashtirish va AI mosliklarini topish`.

**Fallback:** if the form errors, go to `Yuklar` and open the pre-seeded
*Paxta tolasi — 18 tonna* load directly. Same destination, no lost time.

---

## 1:15 — 2:45 · The match screen ⭐ *the centre of the pitch*

The three-stage indicator runs — Filtrlash → Baholash → Optimallashtirish —
then ten ranked carriers appear.

> "Yigirma ikkita mashina o'ttiz olti millisekundda tahlil qilindi."

Point at the header. Those numbers are real, read from the API response.

**Point at rank #1 and its emerald ribbon:**

> "Bu mashina allaqachon Buxoroga bo'sh qaytmoqda. Bu yukni unga bersak, uch
> yuz to'qson to'qqiz kilometr bo'sh yo'l yo'qoladi."

**Hover the `Qaytish yuki` bar.** The popover shows the raw figure behind the
score.

> "Har bir moslik o'zini izohlaydi. Qora quti raqami emas — oltita mezon, har
> biri o'z hissasi bilan."

This is the screenshot for the deck. Let it sit on screen.

**Fallback:** if matching returns nothing, the load's window has expired —
re-run the reset command and open the seeded load.

---

## 2:45 — 3:15 · Accept and track

**Click:** `Taklifni qabul qilish` on rank #1 → trip created.

**Switch tab** to `/map`.

> "Reys yaratildi. Mashina yo'lda — bu jonli xarita, pozitsiyalar har ikki
> soniyada yangilanadi."

**Click** a moving truck → side panel with carrier, capacity, current trip.

**Fallback:** if tiles do not load on venue wifi, the markers and side panel
still work over a black background. Say "the basemap is a public tile service —
our data is the layer on top." Do not wait for tiles.

---

## 3:15 — 4:00 · Trade — the differentiator

**Click:** `Savdo` → the first buyer request (**20 t paxta → Buxoro**).

Quotes load automatically. Point at the comparison strip:

> "Xaridor eng yaqin sotuvchini tanlasa — Samarqand, ikki yuz sakson kilometr —
> yakuniy narx yuqoriroq chiqadi. Platforma Toshkentdagi sotuvchini tanlaydi,
> garchi u ikki baravar uzoq bo'lsa ham, chunki mol va yetkazib berish birga
> hisoblanadi. Sakkiz yarim foiz tejaladi."

> "Bu bizni har qanday 'yuk mashinalari uchun Uber'dan ajratadi."

**Fallback:** if quotes are empty, open a different request — several are
seeded with overlapping categories.

---

## 4:00 — 4:40 · Impact

**Switch tab** to `/impact`. The hero row counts up.

> "Yigirma ming sakkiz yuz to'qson to'rt kilometr bo'sh yo'l yo'q qilindi.
> O'n to'qqiz tonna CO₂. Oltmish sakkiz million so'm haydovchilarga qaytdi."

**Click:** `Parkni optimallashtirish`.

> "Bu — butun parkni bir vaqtda taqsimlash. Oddiy taqsimotda har bir
> joylashtirilgan yukka yuz uch kilometr bo'sh yo'l to'g'ri keladi.
> Optimallashtirilganda — sakson kilometr."

Read the real percentage off the screen. **Do not quote a number from memory** —
it varies with how tight the market is at that moment.

**Fallback:** if the optimiser is slow, the hero row alone carries the section.

---

## 4:40 — 5:00 · Close

Scroll to the methodology footnote.

> "Har bir raqam bazadagi so'rovdan olinadi. Hisoblash usuli shu yerda
> yozilgan — tekshirishingiz mumkin."

Then the ask: pilot with a regional carrier, one corridor, ninety days.

---

## Timing

| Section | Budget | Cumulative |
|---|---|---|
| Landing | 0:30 | 0:30 |
| Post a load | 0:45 | 1:15 |
| **Match screen** | **1:30** | 2:45 |
| Accept + map | 0:30 | 3:15 |
| Trade | 0:45 | 4:00 |
| Impact | 0:40 | 4:40 |
| Close | 0:20 | 5:00 |

**If you are running long, cut in this order:** the map (3:15), then the
landing scroll (0:30). Never cut the match screen or the impact hero row.

---

## Hard rules

1. **Re-seed the morning of the pitch.** Load pickup windows are relative to
   seed time; stale seeds shrink the candidate pool.
2. **Quote numbers off the screen**, never from memory. They move.
3. **Never present the score-vs-acceptance chart as validation.** It is seeded
   history. If asked, say so — see [ANSWERS.md](ANSWERS.md).
4. **Have the offline recording ready.** If the venue network dies entirely,
   play it and narrate live.
