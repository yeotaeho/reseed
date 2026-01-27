from enum import Enum
from typing import List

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
            # 수도권 추가 지역명
            "경기": cls.SEOUL, "경기도": cls.SEOUL, "서울특별시": cls.SEOUL,
            "인천광역시": cls.SEOUL,
            # 강원 (KR-GW)
            "강원": cls.GANGWON, "강원도": cls.GANGWON,
            "춘천": cls.GANGWON, "원주": cls.GANGWON, "강릉": cls.GANGWON,
            "동해": cls.GANGWON, "태백": cls.GANGWON, "속초": cls.GANGWON,
            "삼척": cls.GANGWON, "홍천": cls.GANGWON, "횡성": cls.GANGWON,
            "강원도 태백시": cls.GANGWON, "강원도 춘천시": cls.GANGWON, "강원도 원주시": cls.GANGWON,
            "정선": cls.GANGWON, "영월": cls.GANGWON, "평창": cls.GANGWON,
            "철원": cls.GANGWON, "화천": cls.GANGWON, "양구": cls.GANGWON,
            "인제": cls.GANGWON, "고성": cls.GANGWON, "양양": cls.GANGWON,
            # 충청 (KR-CC)
            "충북": cls.CHUNGCHEONG, "충청북도": cls.CHUNGCHEONG,
            "충남": cls.CHUNGCHEONG, "충청남도": cls.CHUNGCHEONG, "충청": cls.CHUNGCHEONG,
            "대전": cls.CHUNGCHEONG, "대전광역시": cls.CHUNGCHEONG,
            "세종": cls.CHUNGCHEONG, "세종특별자치시": cls.CHUNGCHEONG,
            "청주": cls.CHUNGCHEONG, "충주": cls.CHUNGCHEONG, "제천": cls.CHUNGCHEONG,
            "보은": cls.CHUNGCHEONG, "옥천": cls.CHUNGCHEONG, "영동": cls.CHUNGCHEONG,
            "증평": cls.CHUNGCHEONG, "진천": cls.CHUNGCHEONG, "괴산": cls.CHUNGCHEONG,
            "음성": cls.CHUNGCHEONG, "단양": cls.CHUNGCHEONG,
            "천안": cls.CHUNGCHEONG, "아산": cls.CHUNGCHEONG, "서산": cls.CHUNGCHEONG,
            "당진": cls.CHUNGCHEONG, "공주": cls.CHUNGCHEONG, "보령": cls.CHUNGCHEONG,
            "태안": cls.CHUNGCHEONG, "부여": cls.CHUNGCHEONG, "서천": cls.CHUNGCHEONG,
            "논산": cls.CHUNGCHEONG, "계룡": cls.CHUNGCHEONG, "금산": cls.CHUNGCHEONG,
            # 호남 (KR-HN)
            "전북": cls.HONAM, "전라북도": cls.HONAM,
            "전남": cls.HONAM, "전라남도": cls.HONAM, "전라": cls.HONAM,
            "광주": cls.HONAM, "광주광역시": cls.HONAM,
            "전주": cls.HONAM, "익산": cls.HONAM, "군산": cls.HONAM,
            "정읍": cls.HONAM, "남원": cls.HONAM, "김제": cls.HONAM,
            "완주": cls.HONAM, "진안": cls.HONAM, "무주": cls.HONAM,
            "장수": cls.HONAM, "임실": cls.HONAM, "순창": cls.HONAM,
            "고창": cls.HONAM, "부안": cls.HONAM,
            "목포": cls.HONAM, "여수": cls.HONAM, "순천": cls.HONAM,
            "나주": cls.HONAM, "광양": cls.HONAM, "담양": cls.HONAM,
            "곡성": cls.HONAM, "구례": cls.HONAM, "고흥": cls.HONAM,
            "보성": cls.HONAM, "화순": cls.HONAM, "장흥": cls.HONAM,
            "강진": cls.HONAM, "해남": cls.HONAM, "영암": cls.HONAM,
            "무안": cls.HONAM, "함평": cls.HONAM, "영광": cls.HONAM,
            "장성": cls.HONAM, "완도": cls.HONAM, "진도": cls.HONAM, "신안": cls.HONAM,
            # 경남 (KR-GN)
            "경북": cls.GYEONGNAM, "경상북도": cls.GYEONGNAM,
            "경남": cls.GYEONGNAM, "경상남도": cls.GYEONGNAM, "경상": cls.GYEONGNAM,
            "부산": cls.GYEONGNAM, "부산광역시": cls.GYEONGNAM,
            "울산": cls.GYEONGNAM, "울산광역시": cls.GYEONGNAM,
            "대구": cls.GYEONGNAM, "대구광역시": cls.GYEONGNAM,
            "포항": cls.GYEONGNAM, "경주": cls.GYEONGNAM, "김천": cls.GYEONGNAM,
            "안동": cls.GYEONGNAM, "구미": cls.GYEONGNAM, "영주": cls.GYEONGNAM,
            "영천": cls.GYEONGNAM, "상주": cls.GYEONGNAM, "문경": cls.GYEONGNAM,
            "경산": cls.GYEONGNAM, "군위": cls.GYEONGNAM, "의성": cls.GYEONGNAM,
            "청송": cls.GYEONGNAM, "영양": cls.GYEONGNAM, "영덕": cls.GYEONGNAM,
            "청도": cls.GYEONGNAM, "고령": cls.GYEONGNAM, "성주": cls.GYEONGNAM,
            "칠곡": cls.GYEONGNAM, "예천": cls.GYEONGNAM, "봉화": cls.GYEONGNAM,
            "울진": cls.GYEONGNAM, "울릉": cls.GYEONGNAM,
            "창원": cls.GYEONGNAM, "김해": cls.GYEONGNAM, "양산": cls.GYEONGNAM,
            "거제": cls.GYEONGNAM, "진주": cls.GYEONGNAM, "통영": cls.GYEONGNAM,
            "사천": cls.GYEONGNAM, "밀양": cls.GYEONGNAM, "거창": cls.GYEONGNAM,
            "합천": cls.GYEONGNAM, "하동": cls.GYEONGNAM, "산청": cls.GYEONGNAM,
            "함양": cls.GYEONGNAM, "창녕": cls.GYEONGNAM, "고성": cls.GYEONGNAM,
            "남해": cls.GYEONGNAM, "의령": cls.GYEONGNAM, "함안": cls.GYEONGNAM, "칠원": cls.GYEONGNAM,
            # 제주 (KR-JJ)
            "제주": cls.JEJU, "서귀포": cls.JEJU, "제주도": cls.JEJU, "제주특별자치도": cls.JEJU,
        }
        return mapping.get(region_name, cls.SEOUL).value
    
    @classmethod
    def get_region_names_by_code(cls, region_code: str) -> List[str]:
        """권역코드에 해당하는 모든 세부 지역명 리스트 반환"""
        region_mapping = {
            cls.SEOUL.value: [
                # 서울특별시
                "서울", "서울특별시",
                # 경기도
                "수원", "성남", "고양", "용인", "부천", "안산",
                "안양", "평택", "의정부", "시흥", "김포", "광명",
                "군포", "하남", "오산", "이천", "안성", "구리",
                "남양주", "화성", "양주", "포천", "의왕", "과천",
                "가평", "양평", "여주", "연천", "동두천",
                # 인천광역시
                "인천", "인천광역시",
                # 경기도 전체
                "경기", "경기도"
            ],
            cls.GANGWON.value: [
                "춘천", "원주", "강릉", "동해", "태백", "속초",
                "삼척", "홍천", "횡성",
                # 강원도 전체 및 기타 시군
                "강원", "강원도", "강원도 태백시", "강원도 춘천시", "강원도 원주시",
                "정선", "영월", "평창", "횡성", "홍천", "철원",
                "화천", "양구", "인제", "고성", "양양"
            ],
            cls.CHUNGCHEONG.value: [
                # 충청북도
                "청주", "충주", "제천", "보은", "옥천", "영동",
                "증평", "진천", "괴산", "음성", "단양",
                # 충청남도
                "천안", "아산", "서산", "당진", "공주", "보령",
                "태안", "부여", "서천", "논산", "계룡", "금산",
                # 대전광역시
                "대전", "대전광역시",
                # 세종특별자치시
                "세종", "세종특별자치시",
                # 전체
                "충북", "충청북도", "충남", "충청남도", "충청"
            ],
            cls.HONAM.value: [
                # 전라북도
                "전주", "익산", "군산", "정읍", "남원", "김제",
                "완주", "진안", "무주", "장수", "임실", "순창",
                "고창", "부안",
                # 전라남도
                "목포", "여수", "순천", "나주", "광양", "담양",
                "곡성", "구례", "고흥", "보성", "화순", "장흥",
                "강진", "해남", "영암", "무안", "함평", "영광",
                "장성", "완도", "진도", "신안",
                # 광주광역시
                "광주", "광주광역시",
                # 전체
                "전북", "전라북도", "전남", "전라남도", "전라"
            ],
            cls.GYEONGNAM.value: [
                # 경상북도
                "포항", "경주", "김천", "안동", "구미", "영주",
                "영천", "상주", "문경", "경산", "군위", "의성",
                "청송", "영양", "영덕", "청도", "고령", "성주",
                "칠곡", "예천", "봉화", "울진", "울릉",
                # 경상남도
                "창원", "김해", "양산", "거제", "진주", "통영",
                "사천", "밀양", "거창", "합천", "하동", "산청",
                "함양", "거창", "창녕", "고성", "남해", "의령",
                "함안", "칠원",
                # 부산광역시
                "부산", "부산광역시",
                # 울산광역시
                "울산", "울산광역시",
                # 대구광역시
                "대구", "대구광역시",
                # 전체
                "경북", "경상북도", "경남", "경상남도", "경상"
            ],
            cls.JEJU.value: [
                "제주", "서귀포", "제주도", "제주특별자치도"
            ]
        }
        return region_mapping.get(region_code, [])

