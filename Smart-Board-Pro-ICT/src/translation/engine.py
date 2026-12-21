"""Pure-Python offline bilingual ICT glossary and optional online translator engine."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Tuple


ICT_EN_TO_BN: Dict[str, str] = {
    "algorithm": "অ্যালগরিদম (ধাপে ধাপে সমস্যা সমাধানের পদ্ধতি)",
    "flowchart": "ফ্লোচার্ট (প্রবাহচিত্র)",
    "binary": "বাইনারি (২ ভিত্তিক সংখ্যা পদ্ধতি)",
    "octal": "অক্টাল (৮ ভিত্তিক সংখ্যা পদ্ধতি)",
    "decimal": "ডেসিমেল / দশমিক (১০ ভিত্তিক সংখ্যা পদ্ধতি)",
    "hexadecimal": "হেক্সাডেসিমেল (১৬ ভিত্তিক সংখ্যা পদ্ধতি)",
    "number system": "সংখ্যা পদ্ধতি",
    "logic gate": "লজিক গেট (যুক্তি বর্তনী)",
    "truth table": "সত্যক সারণি",
    "boolean algebra": "বুলিয়ান বীজগণিত",
    "and gate": "অ্যান্ড গেট (AND Gate)",
    "or gate": "অর গেট (OR Gate)",
    "not gate": "নট গেট / ইনভার্টার",
    "nand gate": "ন্যান্ড গেট (সার্বজনীন গেট)",
    "nor gate": "নর গেট (সার্বজনীন গেট)",
    "xor gate": "এক্স-অর গেট",
    "half adder": "হাফ অ্যাডার",
    "full adder": "ফুল অ্যাডার",
    "flip-flop": "ফ্লিপ-ফ্লপ",
    "register": "রেজিস্টার",
    "counter": "কাউন্টার",
    "database": "ডাটাবেজ (উপাত্ত ভান্ডার)",
    "table": "টেবিল / সারণি",
    "primary key": "প্রাইমারি কী (মুখ্য চাবি)",
    "foreign key": "ফরেন কী (বৈদেশিক চাবি)",
    "query": "কোয়েরি (তথ্য অনুসন্ধান)",
    "sql": "স্ট্রাকচার্ড কোয়েরি ল্যাঙ্গুয়েজ (SQL)",
    "normalization": "নরমালাইজেশন",
    "entity": "এনটিটি (সত্তা)",
    "attribute": "অ্যাট্রিবিউট (বৈশিষ্ট্য)",
    "relationship": "রিলেশনশিপ (সম্পর্ক)",
    "html": "হাইপারটেক্সট মার্কআপ ল্যাঙ্গুয়েজ (HTML)",
    "hyperlink": "হাইপারলিংক",
    "web browser": "ওয়েব ব্রাউজার",
    "server": "সার্ভার",
    "client": "ক্লায়েন্ট",
    "ip address": "আইপি ঠিকানা",
    "dns": "ডোমেইন নেম সিস্টেম (DNS)",
    "bandwidth": "ব্যান্ডউইথ (ডেটা স্থানান্তর গতি)",
    "topology": "নেটওয়ার্ক টপোলজি",
    "star topology": "স্টার টপোলজি",
    "bus topology": "বাস টপোলজি",
    "ring topology": "রিং টপোলজি",
    "mesh topology": "মেশ টপোলজি",
    "router": "রাউটার",
    "switch": "সুইচ",
    "protocol": "প্রোটোকল (নিয়মনীতি)",
    "encryption": "এনক্রিপশন (তথ্য গোপনকরণ)",
    "cyber security": "সাইবার নিরাপত্তা",
    "artificial intelligence": "কৃত্রিম বুদ্ধিমত্তা (AI)",
    "virtual reality": "ভার্চুয়াল রিয়েলিটি (VR)",
    "biometrics": "বায়োমেট্রিক্স",
    "nanotechnology": "ন্যানোটেকনোলজি",
    "robotics": "রোবটিক্স",
    "compiler": "কম্পাইলার",
    "interpreter": "ইন্টারপ্রেটার",
    "variable": "ভ্যারিয়েবল (চলক)",
    "constant": "কনস্ট্যান্ট (ধ্রুবক)",
    "loop": "লুপ (পুনরাবৃত্তি)",
    "array": "অ্যারে",
    "function": "ফাংশন",
    "pointer": "পয়েন্টার",
    "recursion": "রিকার্সন",
    "conditional statement": "শর্তসাপেক্ষ বিবৃতি",
    "input": "ইনপুট (প্রদান)",
    "output": "আউটপুট (ফলাফল)",
    "process": "প্রক্রিয়া",
    "unicode": "ইউনিকোড",
    "ascii": "অ্যাসকি (ASCII)",
    "bit": "বিট (বাইনারি ডিজিট)",
    "byte": "বাইট (৮ বিট)",
    "cloud computing": "ক্লাউড কম্পিউটিং",
    "iot": "ইন্টারনেট অব থিংস (IoT)",
    "homework": "বাড়ির কাজ",
    "exercise": "অনুশীলনী",
    "question": "প্রশ্ন",
    "answer": "উত্তর",
    "example": "উদাহরণ",
    "definition": "সংজ্ঞা",
    "summary": "সারসংক্ষেপ",
    "welcome to class": "ক্লাসে স্বাগতম",
    "good morning": "সুপ্রভাত",
    "pay attention": "মনোযোগ দিন",
    "write this down": "এটি খাতায় লিখে নাও",
}


@dataclass
class TranslationResult:
    source_text: str
    translated_text: str
    direction: str
    mode: str


class TranslatorEngine:
    """Offline bilingual ICT glossary + optional online translation API client."""

    def __init__(self, endpoint: str = "https://api.mymemory.translated.net/get") -> None:
        self.endpoint = endpoint
        self._bn_to_en: Dict[str, str] = {v.split(" (")[0].strip(): k for k, v in ICT_EN_TO_BN.items()}

    def search_glossary(self, query: str) -> List[Tuple[str, str]]:
        q = query.strip().lower()
        if not q:
            return sorted(ICT_EN_TO_BN.items())
        return [
            (en, bn)
            for en, bn in sorted(ICT_EN_TO_BN.items())
            if q in en.lower() or q in bn.lower()
        ]

    def translate(
        self, text: str, source_lang: str = "en", target_lang: str = "bn", allow_online: bool = False
    ) -> TranslationResult:
        cleaned = text.strip()
        if not cleaned:
            return TranslationResult("", "", f"{source_lang}->{target_lang}", "offline-dictionary")

        lower = cleaned.lower()
        if source_lang == "en" and target_lang == "bn":
            if lower in ICT_EN_TO_BN:
                return TranslationResult(cleaned, ICT_EN_TO_BN[lower], "en->bn", "offline-dictionary")
            words = lower.split()
            if len(words) > 1 and all(w in ICT_EN_TO_BN for w in words):
                joined = " ".join(ICT_EN_TO_BN[w].split(" (")[0] for w in words)
                return TranslationResult(cleaned, joined, "en->bn", "offline-dictionary")
        elif source_lang == "bn" and target_lang == "en":
            for bn_key, en_val in self._bn_to_en.items():
                if cleaned == bn_key or cleaned in bn_key:
                    return TranslationResult(cleaned, en_val.title(), "bn->en", "offline-dictionary")

        if allow_online:
            try:
                params = urllib.parse.urlencode(
                    {"q": cleaned, "langpair": f"{source_lang}|{target_lang}"}
                )
                url = f"{self.endpoint}?{params}"
                req = urllib.request.Request(url, headers={"User-Agent": "SmartBoardProICT/1.0"})
                with urllib.request.urlopen(req, timeout=5.0) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                translated = str(data.get("responseData", {}).get("translatedText", "")).strip()
                if translated:
                    return TranslationResult(cleaned, translated, f"{source_lang}->{target_lang}", "online-api")
            except Exception:
                pass

        matches = self.search_glossary(cleaned)
        if matches:
            suggestions = "; ".join(f"{en} = {bn}" for en, bn in matches[:3])
            return TranslationResult(
                cleaned,
                f"Offline glossary matches:\n{suggestions}",
                f"{source_lang}->{target_lang}",
                "offline-fallback",
            )

        return TranslationResult(
            cleaned,
            "No exact offline dictionary entry found. Enable Online Translation in settings or choose a term from the ICT Glossary below.",
            f"{source_lang}->{target_lang}",
            "offline-fallback",
        )
