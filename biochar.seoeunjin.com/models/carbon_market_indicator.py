from sqlalchemy import Column, Integer, Float, DateTime, String
from bases.biochar_bases import Base

class CarbonMarketIndicator(Base):
    """탄소 시장 지표 모델 (테이블은 이미 NeonDB에 생성됨)"""
    __tablename__ = "carbon_market_indicators"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # serial
    timestamp = Column(DateTime, nullable=False)  # timestamp
    region_code = Column(String(10), nullable=False)  # varchar(10)
    carbon_credit_price = Column(Float, nullable=False)  # numeric (탄소배출권 가격 원/tCO2)

