"""Realistic Uzbek freight, fleet and identity data for the seeded demo."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.models.enums import CargoType, VehicleType

UZBEK_FIRST_NAMES: tuple[str, ...] = (
    "Javohir", "Sardor", "Bekzod", "Otabek", "Jasur", "Aziz", "Rustam", "Shohruh",
    "Dilshod", "Ulug'bek", "Sanjar", "Bobur", "Akmal", "Farrux", "Nodir", "Temur",
    "Alisher", "Anvar", "Baxtiyor", "Davron", "Elyor", "Faridun", "G'ayrat", "Hasan",
    "Islom", "Kamol", "Lutfulla", "Mirzo", "Nurbek", "Oybek", "Qahramon", "Ravshan",
    "Sherzod", "Toshpo'lat", "Umid", "Vohid", "Xurshid", "Yusuf", "Zafar", "Doniyor",
    "Malika", "Nilufar", "Zilola", "Kamola", "Sevara", "Dilnoza", "Gulnoza", "Feruza",
    "Maftuna", "Shahzoda",
)

UZBEK_LAST_NAMES: tuple[str, ...] = (
    "Ibragimov", "Karimov", "Rahimov", "Yusupov", "Tursunov", "Abdullayev", "Nazarov",
    "Ergashev", "Sultonov", "Qodirov", "Xolmatov", "Sobirov", "Mirzayev", "Yo'ldoshev",
    "Bek'murodov", "Jo'rayev", "Umarov", "Toshmatov", "Saidov", "Alimov", "Hakimov",
    "Rasulov", "Muminov", "Normatov", "Ochilov", "Po'latov", "Qurbonov", "Sharipov",
    "Tolipov", "Usmonov", "Valiyev", "Xudoyberdiyev", "Yakubov", "Zokirov", "Ahmedov",
    "Bozorov", "Davlatov", "Eshonov", "Fayzullayev", "G'ulomov",
)

CARRIER_COMPANY_PREFIXES: tuple[str, ...] = (
    "Yo'l", "Karvon", "Temir", "Silk", "Osiyo", "Buyuk", "Zarafshon", "Amudaryo",
    "Chirchiq", "Nurafshon", "Oltin", "Sharq", "Turon", "Registon", "Sug'diyona",
)
CARRIER_COMPANY_SUFFIXES: tuple[str, ...] = (
    "Trans", "Logistics", "Cargo", "Yuk Servis", "Express", "Transport", "Line",
)

SHIPPER_COMPANY_PREFIXES: tuple[str, ...] = (
    "Paxta", "Meva", "To'qimachilik", "Qurilish", "Agro", "Farg'ona", "Toshkent",
    "Buxoro", "Samarqand", "Xorazm", "Navoiy", "Andijon", "Milliy", "Yangi",
)
SHIPPER_COMPANY_SUFFIXES: tuple[str, ...] = (
    "Invest", "Group", "Savdo", "Industry", "Kombinat", "Agro", "Textile", "Trade",
)


@dataclass(frozen=True)
class VehicleSpec:
    """Capability envelope for a class of truck."""

    v_type: VehicleType
    capacity_kg: tuple[int, int]
    volume_m3: tuple[float, float]
    models: tuple[str, ...]
    fuel_l_per_100km: tuple[float, float]
    #: Reefers carry an active temperature range; everything else does not.
    temp_range: tuple[int, int] | None = None
    can_carry_adr: bool = False


VEHICLE_SPECS: tuple[VehicleSpec, ...] = (
    VehicleSpec(
        VehicleType.TENT,
        capacity_kg=(12_000, 24_000),
        volume_m3=(60.0, 92.0),
        models=("MAN TGX 18.440", "Volvo FH 460", "Scania R450", "DAF XF 105", "Isuzu Forward"),
        fuel_l_per_100km=(28.0, 36.0),
    ),
    VehicleSpec(
        VehicleType.REEFER,
        capacity_kg=(8_000, 22_000),
        volume_m3=(45.0, 86.0),
        models=(
            "Mercedes Actros 1845", "Volvo FH 500 Reefer",
            "Schmitz SKO 24", "Isuzu Elf Reefer",
        ),
        fuel_l_per_100km=(32.0, 41.0),
        temp_range=(-22, 12),
    ),
    VehicleSpec(
        VehicleType.FLATBED,
        capacity_kg=(15_000, 30_000),
        volume_m3=(50.0, 80.0),
        models=("KAMAZ 65117", "MAN TGS 26.400", "Howo ZZ1257", "Shacman F3000"),
        fuel_l_per_100km=(30.0, 40.0),
    ),
    VehicleSpec(
        VehicleType.TANKER,
        capacity_kg=(18_000, 32_000),
        volume_m3=(28.0, 40.0),
        models=("MAN TGS 33.400 Tanker", "KAMAZ 6520 Tanker", "Volvo FM 440 Tanker"),
        fuel_l_per_100km=(33.0, 43.0),
        can_carry_adr=True,
    ),
    VehicleSpec(
        VehicleType.CONTAINER,
        capacity_kg=(20_000, 30_000),
        volume_m3=(65.0, 76.0),
        models=("Scania G410 Container", "DAF CF 85 Container", "Howo A7 Container"),
        fuel_l_per_100km=(31.0, 39.0),
    ),
    VehicleSpec(
        VehicleType.DUMP,
        capacity_kg=(15_000, 35_000),
        volume_m3=(18.0, 32.0),
        models=("KAMAZ 6520", "Howo ZZ3257", "Shacman SX3256", "MAN TGS 41.400"),
        fuel_l_per_100km=(34.0, 45.0),
    ),
    VehicleSpec(
        VehicleType.BOX,
        capacity_kg=(3_000, 12_000),
        volume_m3=(20.0, 52.0),
        models=("Isuzu NQR 90", "Hyundai HD78", "Mercedes Atego 1218", "JAC N120"),
        fuel_l_per_100km=(18.0, 27.0),
    ),
    VehicleSpec(
        VehicleType.LOWBOY,
        capacity_kg=(25_000, 40_000),
        volume_m3=(30.0, 45.0),
        models=("Volvo FH16 750 Lowboy", "MAN TGX 41.640", "KAMAZ 65225 Lowboy"),
        fuel_l_per_100km=(38.0, 52.0),
    ),
)


@dataclass(frozen=True)
class CargoSpec:
    """A kind of freight that actually moves on Uzbek roads."""

    title: str
    c_type: CargoType
    #: kg of payload per cubic metre — drives realistic weight/volume pairs.
    density_kg_m3: tuple[float, float]
    allowed_v_types: tuple[VehicleType, ...]
    weight_kg: tuple[int, int]
    temp_range: tuple[int, int] | None = None
    adr_class: str | None = None
    trade_category: str | None = None
    descriptions: tuple[str, ...] = field(default_factory=tuple)


CARGO_CATALOG: tuple[CargoSpec, ...] = (
    CargoSpec(
        title="Paxta tolasi",
        c_type=CargoType.BULK,
        # Baled cotton, not loose — otherwise an 18 t load needs more cubic
        # metres than any trailer in the fleet and matches nothing.
        density_kg_m3=(230.0, 300.0),
        allowed_v_types=(VehicleType.TENT, VehicleType.FLATBED, VehicleType.CONTAINER),
        weight_kg=(12_000, 22_000),
        trade_category="cotton",
        descriptions=("Presslangan paxta tolasi, quruq yuk", "Toza paxta tolasi, eksport uchun"),
    ),
    CargoSpec(
        title="Yangi mevalar",
        c_type=CargoType.PERISHABLE,
        density_kg_m3=(280.0, 400.0),
        allowed_v_types=(VehicleType.REEFER,),
        weight_kg=(6_000, 18_000),
        temp_range=(2, 8),
        trade_category="fruit",
        descriptions=("Uzum, shaftoli va o'rik — sovutgich talab qilinadi",),
    ),
    CargoSpec(
        title="To'qimachilik mahsulotlari",
        c_type=CargoType.GENERAL,
        density_kg_m3=(200.0, 300.0),
        allowed_v_types=(VehicleType.TENT, VehicleType.BOX, VehicleType.CONTAINER),
        weight_kg=(4_000, 16_000),
        trade_category="textile",
        descriptions=("O'ralgan trikotaj mato, palletlarda",),
    ),
    CargoSpec(
        title="Sement",
        c_type=CargoType.BULK,
        density_kg_m3=(1_200.0, 1_500.0),
        allowed_v_types=(VehicleType.DUMP, VehicleType.FLATBED, VehicleType.TENT),
        weight_kg=(18_000, 30_000),
        trade_category="cement",
        descriptions=("M400 sement, qoplarda, 50 kg",),
    ),
    CargoSpec(
        title="Mineral o'g'it",
        c_type=CargoType.HAZARDOUS,
        density_kg_m3=(900.0, 1_100.0),
        allowed_v_types=(VehicleType.TANKER, VehicleType.TENT),
        weight_kg=(15_000, 26_000),
        adr_class="5.1",
        trade_category="fertilizer",
        descriptions=("Ammiakli selitra — ADR 5.1 ruxsatnomasi talab qilinadi",),
    ),
    CargoSpec(
        title="Avto ehtiyot qismlari",
        c_type=CargoType.FRAGILE,
        density_kg_m3=(200.0, 320.0),
        allowed_v_types=(VehicleType.BOX, VehicleType.TENT),
        weight_kg=(2_000, 9_000),
        trade_category="auto_parts",
        descriptions=("GM Uzbekistan uchun ehtiyot qismlar, ehtiyotkorlik bilan",),
    ),
    CargoSpec(
        title="Sut mahsulotlari",
        c_type=CargoType.PERISHABLE,
        density_kg_m3=(600.0, 900.0),
        allowed_v_types=(VehicleType.REEFER,),
        weight_kg=(5_000, 14_000),
        temp_range=(0, 6),
        trade_category="dairy",
        descriptions=("Sut, qatiq va pishloq — uzluksiz sovuq zanjir",),
    ),
    CargoSpec(
        title="Dizel yoqilg'isi",
        c_type=CargoType.LIQUID,
        density_kg_m3=(820.0, 850.0),
        allowed_v_types=(VehicleType.TANKER,),
        weight_kg=(18_000, 28_000),
        adr_class="3",
        trade_category="fuel",
        descriptions=("Dizel yoqilg'isi — ADR 3 sinf",),
    ),
    CargoSpec(
        title="Qurilish texnikasi",
        c_type=CargoType.OVERSIZED,
        density_kg_m3=(700.0, 1_000.0),
        allowed_v_types=(VehicleType.LOWBOY,),
        weight_kg=(20_000, 36_000),
        trade_category="machinery",
        descriptions=("Ekskavator, past ramali tralda tashiladi",),
    ),
    CargoSpec(
        title="Konteyner yuki",
        c_type=CargoType.GENERAL,
        density_kg_m3=(250.0, 450.0),
        allowed_v_types=(VehicleType.CONTAINER,),
        weight_kg=(10_000, 24_000),
        trade_category="containerised",
        descriptions=("40 futlik konteyner, muhrlangan",),
    ),
    CargoSpec(
        title="Qurilish materiallari",
        c_type=CargoType.GENERAL,
        density_kg_m3=(600.0, 900.0),
        allowed_v_types=(VehicleType.FLATBED, VehicleType.TENT, VehicleType.DUMP),
        weight_kg=(10_000, 25_000),
        trade_category="construction",
        descriptions=("G'isht va armatura, palletlarda",),
    ),
    CargoSpec(
        title="Don mahsulotlari",
        c_type=CargoType.BULK,
        density_kg_m3=(700.0, 800.0),
        allowed_v_types=(VehicleType.TENT, VehicleType.DUMP, VehicleType.CONTAINER),
        weight_kg=(14_000, 26_000),
        trade_category="grain",
        descriptions=("Bug'doy doni, quruq va toza",),
    ),
)

#: Categories offered on the buyer↔seller commerce layer.
TRADE_CATEGORIES: tuple[str, ...] = (
    "cotton", "fruit", "textile", "cement", "fertilizer",
    "grain", "dairy", "construction", "auto_parts",
)

TRADE_UNITS: dict[str, tuple[str, float, tuple[int, int]]] = {
    # category: (unit, kg per unit, unit price range in UZS)
    "cotton": ("ton", 1000.0, (9_800_000, 12_400_000)),
    "fruit": ("ton", 1000.0, (4_200_000, 7_600_000)),
    "textile": ("ton", 1000.0, (14_000_000, 21_000_000)),
    "cement": ("ton", 1000.0, (820_000, 1_140_000)),
    "fertilizer": ("ton", 1000.0, (2_600_000, 3_900_000)),
    "grain": ("ton", 1000.0, (3_100_000, 4_400_000)),
    "dairy": ("ton", 1000.0, (8_400_000, 11_200_000)),
    "construction": ("pallet", 900.0, (1_400_000, 2_300_000)),
    "auto_parts": ("pallet", 600.0, (7_200_000, 13_500_000)),
}

TRADE_TITLES: dict[str, tuple[str, ...]] = {
    "cotton": ("Paxta tolasi, 1-navli", "Presslangan paxta, eksport sifati"),
    "fruit": ("Yangi uzum, Samarqand", "O'rik va shaftoli, yangi uzilgan"),
    "textile": ("Trikotaj mato, 100% paxta", "Tayyor to'qimachilik mahsulotlari"),
    "cement": ("Sement M400, qoplarda", "Portlandsement M500"),
    "fertilizer": ("Ammiakli selitra", "Karbamid o'g'iti"),
    "grain": ("Bug'doy doni, oziq-ovqat navi", "Arpa doni, yem uchun"),
    "dairy": ("Pishloq va sariyog'", "Quruq sut kukuni"),
    "construction": ("Qizil g'isht, palletlarda", "Armatura va profil"),
    "auto_parts": ("Avto ehtiyot qismlari to'plami", "Dvigatel qismlari"),
}

#: Uzbek plate format: 01 A 123 BC — region code, series letter, digits, letters.
PLATE_REGION_CODES: tuple[str, ...] = (
    "01", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "85", "90", "95",
)
PLATE_LETTERS: str = "ABCDEFGHJKLMNPRSTUVXYZ"
