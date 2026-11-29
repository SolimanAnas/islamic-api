from app.utils.arabic import is_arabic, matcher, normalize


def test_strips_tashkeel_and_uthmani_marks():
    assert normalize("ٱلرَّحۡمَٰنِ") == "الرحمن"
    assert normalize("الرَّحْمَٰنِ") == "الرحمن"


def test_folds_letter_variants():
    assert normalize("أإآٱ") == "اااا"
    assert normalize("رحمة") == normalize("رحمه")
    assert normalize("على") == normalize("علي")


def test_drops_punctuation_and_brackets():
    assert normalize("﴿قُلْ هُوَ اللَّهُ أَحَدٌ﴾") == "قل هو الله احد"
    assert normalize("«قال»: نعم!") == "قال نعم"


def test_drops_invisible_characters():
    assert normalize("سبحان\u200f الله\ufeff") == "سبحان الله"


def test_latin_is_case_folded():
    assert normalize("Ayat AL-Kursi") == "ayat al kursi"


def test_matcher_modes():
    hay = normalize("إِنَّمَا الْأَعْمَالُ بِالنِّيَّاتِ")
    assert matcher("الاعمال بالنيات")(hay)
    assert not matcher("بالنيات الاعمال")(hay)
    assert matcher("بالنيات الاعمال", "all")(hay)
    assert matcher("صلاة النيات", "any")(hay)
    assert not matcher("صلاة زكاة", "any")(hay)


def test_is_arabic():
    assert is_arabic("سلام")
    assert not is_arabic("peace")
