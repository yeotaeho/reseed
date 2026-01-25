from enum import Enum

class RegionCode(str, Enum):
    """한국 전력 시스템 권역코드"""
    SEOUL = "KR-SU"  # 수도권 (서울, 경기, 인천)
    GANGWON = "KR-GW"  # 강원
    CHUNGCHEONG = "KR-CC"  # 충청 (충북, 충남, 대전, 세종)
    HONAM = "KR-HN"  # 호남 (전북, 전남, 광주)
    GYEONGNAM = "KR-GN"  # 경남 (경남, 부산, 울산, 대구)
    JEJU = "KR-JJ"  # 제주
    
    @classmethod
    def from_region_name(cls, region_name: str) -> str:
        """지역명을 권역코드로 변환"""
        mapping = {
            # 수도권 (KR-SU)
            "서울": cls.SEOUL,
            "경기": cls.SEOUL,  # 경기도는 수도권
            "수원": cls.SEOUL, "성남": cls.SEOUL, "고양": cls.SEOUL,
            "용인": cls.SEOUL, "부천": cls.SEOUL, "안산": cls.SEOUL,
            "안양": cls.SEOUL, "평택": cls.SEOUL, "의정부": cls.SEOUL,
            "시흥": cls.SEOUL, "김포": cls.SEOUL, "광명": cls.SEOUL,
            "군포": cls.SEOUL, "하남": cls.SEOUL, "오산": cls.SEOUL,
            "이천": cls.SEOUL, "안성": cls.SEOUL, "구리": cls.SEOUL,
            "남양주": cls.SEOUL, "화성": cls.SEOUL, "양주": cls.SEOUL,
            "포천": cls.SEOUL, "의왕": cls.SEOUL, "과천": cls.SEOUL,
            "가평": cls.SEOUL, "양평": cls.SEOUL, "여주": cls.SEOUL,
            "연천": cls.SEOUL, "동두천": cls.SEOUL, "인천": cls.SEOUL,
            # 강원 (KR-GW)
            "강원": cls.GANGWON,  # 강원도 전체
            "춘천": cls.GANGWON, "원주": cls.GANGWON, "강릉": cls.GANGWON,
            "동해": cls.GANGWON, "태백": cls.GANGWON, "속초": cls.GANGWON,
            "삼척": cls.GANGWON, "홍천": cls.GANGWON, "횡성": cls.GANGWON,
            # 충청 (KR-CC)
            "충북": cls.CHUNGCHEONG,  # 충청북도
            "충남": cls.CHUNGCHEONG,  # 충청남도
            "대전": cls.CHUNGCHEONG, "세종": cls.CHUNGCHEONG,
            "청주": cls.CHUNGCHEONG, "충주": cls.CHUNGCHEONG,
            "천안": cls.CHUNGCHEONG, "아산": cls.CHUNGCHEONG,
            "서산": cls.CHUNGCHEONG, "당진": cls.CHUNGCHEONG,
            # 호남 (KR-HN)
            "전북": cls.HONAM,  # 전라북도
            "전남": cls.HONAM,  # 전라남도
            "광주": cls.HONAM, "전주": cls.HONAM, "익산": cls.HONAM,
            "군산": cls.HONAM, "목포": cls.HONAM, "여수": cls.HONAM,
            "순천": cls.HONAM, "나주": cls.HONAM,
            # 경남 (KR-GN) - 경북도도 같은 권역으로 처리
            "경북": cls.GYEONGNAM,  # 경상북도
            "경남": cls.GYEONGNAM,  # 경상남도
            "부산": cls.GYEONGNAM, "울산": cls.GYEONGNAM, "대구": cls.GYEONGNAM,
            "창원": cls.GYEONGNAM, "김해": cls.GYEONGNAM, "양산": cls.GYEONGNAM,
            "거제": cls.GYEONGNAM, "진주": cls.GYEONGNAM, "통영": cls.GYEONGNAM,
            # 제주 (KR-JJ)
            "제주": cls.JEJU, "서귀포": cls.JEJU,
        }
        return mapping.get(region_name, cls.SEOUL).value

