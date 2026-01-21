from sqlalchemy import Column, Integer, Float, DateTime, String
from bases.re100_bases import Base

class RenewableEnergyReport(Base):
    """재생에너지 리포트 모델 (테이블은 이미 NeonDB에 생성됨)"""
    __tablename__ = "energy_status"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # serial
    timestamp = Column(DateTime, nullable=False)  # timestamp
    region_code = Column(String(10), nullable=False)  # varchar(10)
    surplus_power_mw = Column(Float, nullable=False)  # numeric
    predicted_duration_mins = Column(Integer, nullable=False)  # numeric/integer (분 단위)

