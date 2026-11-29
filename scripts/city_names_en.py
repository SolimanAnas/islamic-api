"""English names for Tasbee7 cities that have no English alias in data/cities.js.

Used by sync_from_tasbee7.py to add `name_en`, so that /v1/prayer/times?city=Karachi
works as well as ?city=كراتشي. Cities not listed here can still be found by their
Arabic name or by coordinates.
"""

CITY_NAMES_EN = {
    # Jordan, Lebanon, Syria
    "إربد": "Irbid", "الزرقاء": "Zarqa", "العقبة": "Aqaba", "مادبا": "Madaba", "السلط": "Salt",
    "جرش": "Jerash", "الكرك": "Karak", "معان": "Ma'an", "المفرق": "Mafraq",
    "طرابلس": "Tripoli (Lebanon)", "صيدا": "Sidon", "صور": "Tyre", "زحلة": "Zahle", "بعلبك": "Baalbek",
    "جبيل": "Byblos", "النبطية": "Nabatieh",
    "حلب": "Aleppo", "حمص": "Homs", "اللاذقية": "Latakia", "حماة": "Hama", "دير الزور": "Deir ez-Zor",
    "الرقة": "Raqqa", "الحسكة": "Al-Hasakah", "إدلب": "Idlib", "طرطوس": "Tartus", "درعا": "Daraa",
    "السويداء": "As-Suwayda",
    # Palestine
    "غزة": "Gaza", "رام الله": "Ramallah", "الخليل": "Hebron", "نابلس": "Nablus", "بيت لحم": "Bethlehem",
    "أريحا": "Jericho", "طولكرم": "Tulkarm", "قلقيلية": "Qalqilya", "جنين": "Jenin", "رفح": "Rafah",
    "خان يونس": "Khan Yunis", "دير البلح": "Deir al-Balah", "يافا": "Jaffa", "حيفا": "Haifa",
    "الناصرة": "Nazareth", "عكا": "Acre",
    # Iraq
    "البصرة": "Basra", "أربيل": "Erbil", "النجف": "Najaf", "الموصل": "Mosul", "كربلاء": "Karbala",
    "السليمانية": "Sulaymaniyah", "كركوك": "Kirkuk", "الحلة": "Hillah", "الرمادي": "Ramadi",
    "الفلوجة": "Fallujah", "العمارة": "Amarah", "الناصرية": "Nasiriyah", "سامراء": "Samarra",
    "تكريت": "Tikrit", "بعقوبة": "Baqubah", "الكوت": "Kut", "الديوانية": "Diwaniyah", "السماوة": "Samawah",
    "دهوك": "Duhok", "زاخو": "Zakho",
    # Gulf
    "الريان": "Al Rayyan", "الوكرة": "Al Wakrah", "الخور": "Al Khor",
    "الأحمدي": "Ahmadi", "الجهراء": "Jahra", "الفروانية": "Farwaniya", "حولي": "Hawalli",
    "المحرق": "Muharraq", "الرفاع": "Riffa", "مدينة عيسى": "Isa Town",
    "صحار": "Sohar", "نزوى": "Nizwa", "البريمي": "Al Buraimi", "الرستاق": "Rustaq", "عبري": "Ibri",
    "السيب": "Seeb", "الدقم": "Duqm",
    # Yemen
    "تعز": "Taiz", "الحديدة": "Hodeidah", "المكلا": "Mukalla", "إب": "Ibb", "ذمار": "Dhamar",
    "مأرب": "Marib", "سيئون": "Seiyun", "صعدة": "Saada", "سقطرى": "Socotra",
    # Morocco
    "مراكش": "Marrakesh", "طنجة": "Tangier", "فاس": "Fez", "مكناس": "Meknes", "أكادير": "Agadir",
    "وجدة": "Oujda", "تطوان": "Tetouan", "سلا": "Sale", "الجديدة": "El Jadida", "آسفي": "Safi",
    "بني ملال": "Beni Mellal", "الناظور": "Nador", "الحسيمة": "Al Hoceima", "شفشاون": "Chefchaouen",
    "الصويرة": "Essaouira", "ورزازات": "Ouarzazate", "العيون": "Laayoune", "الداخلة": "Dakhla",
    # Algeria
    "وهران": "Oran", "قسنطينة": "Constantine", "عنابة": "Annaba", "باتنة": "Batna", "بجاية": "Bejaia",
    "تلمسان": "Tlemcen", "سطيف": "Setif", "ورقلة": "Ouargla", "البليدة": "Blida", "الشلف": "Chlef",
    "سيدي بلعباس": "Sidi Bel Abbes", "سكيكدة": "Skikda", "مستغانم": "Mostaganem", "غرداية": "Ghardaia",
    "تمنراست": "Tamanrasset", "بسكرة": "Biskra", "تيزي وزو": "Tizi Ouzou",
    # Tunisia
    "صفاقس": "Sfax", "سوسة": "Sousse", "بنزرت": "Bizerte", "القيروان": "Kairouan", "قابس": "Gabes",
    "المهدية": "Mahdia", "نابل": "Nabeul", "الحمامات": "Hammamet", "المنستير": "Monastir",
    "قفصة": "Gafsa", "توزر": "Tozeur", "جربة": "Djerba",
    # Libya
    "بنغازي": "Benghazi", "مصراتة": "Misrata", "سبها": "Sabha", "سرت": "Sirte", "طبرق": "Tobruk",
    "درنة": "Derna", "الزاوية": "Zawiya", "غدامس": "Ghadames",
    # Mauritania, Somalia, Djibouti
    "نواكشوط": "Nouakchott", "نواذيبو": "Nouadhibou", "برعو": "Burao", "بربرة": "Berbera",
    "غاروي": "Garowe", "بيدوا": "Baidoa", "جيبوتي": "Djibouti",
    # Africa
    "أسمرة": "Asmara", "مصوع": "Massawa", "أديس أبابا": "Addis Ababa", "جيجيغا": "Jijiga",
    "موروني": "Moroni", "نجامينا": "N'Djamena", "كانو": "Kano", "أبوجا": "Abuja", "لاغوس": "Lagos",
    "داكار": "Dakar", "باماكو": "Bamako", "نيامي": "Niamey", "واغادوغو": "Ouagadougou",
    "كوناكري": "Conakry", "نيروبي": "Nairobi", "مومباسا": "Mombasa", "دار السلام": "Dar es Salaam",
    "كمبالا": "Kampala", "جوبا": "Juba",
    # Turkey, Iran, South and South-East Asia
    "أنقرة": "Ankara", "إزمير": "Izmir", "بورصة": "Bursa", "أنطاليا": "Antalya", "قونية": "Konya",
    "أضنة": "Adana", "غازي عنتاب": "Gaziantep",
    "طهران": "Tehran", "مشهد": "Mashhad", "أصفهان": "Isfahan", "شيراز": "Shiraz", "تبريز": "Tabriz",
    "كراتشي": "Karachi", "لاهور": "Lahore", "إسلام آباد": "Islamabad", "روالبندي": "Rawalpindi",
    "بيشاور": "Peshawar", "ملتان": "Multan",
    "جورج تاون": "George Town", "جوهور باهرو": "Johor Bahru", "كوتا كينابالو": "Kota Kinabalu",
    "سورابايا": "Surabaya", "باندونغ": "Bandung", "ميدان": "Medan",
    "دكا": "Dhaka", "تشيتاغونغ": "Chittagong",
    # Europe and Russia
    "برلين": "Berlin", "مدريد": "Madrid", "روما": "Rome", "أمستردام": "Amsterdam", "بروكسل": "Brussels",
    "فيينا": "Vienna", "زيورخ": "Zurich", "ستوكهولم": "Stockholm", "أوسلو": "Oslo",
    "كوبنهاجن": "Copenhagen", "موسكو": "Moscow", "سانت بطرسبرغ": "Saint Petersburg",
    # North America, Australia
    "واشنطن": "Washington", "لوس أنجلوس": "Los Angeles", "شيكاغو": "Chicago", "هيوستن": "Houston",
    "فينيكس": "Phoenix", "فيلادلفيا": "Philadelphia", "سان أنطونيو": "San Antonio",
    "سان دييغو": "San Diego", "دالاس": "Dallas", "سان فرانسيسكو": "San Francisco",
    "مونتريال": "Montreal", "فانكوفر": "Vancouver", "أوتاوا": "Ottawa",
    "ملبورن": "Melbourne", "بريسبان": "Brisbane", "بيرث": "Perth", "أديلايد": "Adelaide",
}
