from typing import Dict
import logging

logger = logging.getLogger(__name__)

class H2OptimizationAgent:
    """수소 생산 최적화 에이전트"""
    
    def __init__(self, system_config, env_config):
        """
        Args:
            system_config: H2SystemConfig 객체
            env_config: EnvironmentalConfig 객체
        """
        self.sys = system_config
        self.env = env_config
    
    def calculate_optimal_action(
        self, 
        market_data, 
        env_indicator
    ) -> Dict:
        """
        최적 행동 계산
        
        Args:
            market_data: H2MarketIndicator 객체 (smp_price, h2_price, surplus_mw)
            env_indicator: EnvironmentalIndicator 객체 (carbon_credit_price_ton)
        
        Returns:
            최적화 결과 딕셔너리
        """
        # 1. 생산 가능량 계산
        surplus_mw = market_data.surplus_mw or 0.0
        system_limit = self.sys.system_limit_mw or 0.0
        
        usable_mw = min(surplus_mw, system_limit)
        
        if usable_mw <= 0:
            return {
                "action": "IDLE",
                "expected_profit": 0.0,
                "h2_production_kg": 0.0,
                "carbon_reduction_kg": 0.0,
                "usable_mw": 0.0,
                "h2_sales_revenue": 0.0,
                "carbon_value": 0.0,
                "subsidy_revenue": 0.0,
                "power_sell_revenue": 0.0,
                "total_cost": 0.0,
                "smp_price": market_data.smp_price or 0.0,
                "h2_price": market_data.h2_price or 0.0,
                "surplus_mw": surplus_mw,
                "carbon_credit_price": env_indicator.carbon_credit_price_ton or 0.0,
            }
        
        # 수소 생산량 계산 (kg)
        # MWh = MW * 1시간, kg = MWh * kg_per_mwh * efficiency
        mwh = usable_mw * 1.0  # 1시간 기준
        kg_per_mwh = self.sys.kg_per_mwh or 18.5
        efficiency_pct = self.sys.efficiency_pct or 95.0
        h2_production = mwh * kg_per_mwh * (efficiency_pct / 100.0)
        
        # 2. 수소 생산 수익 계산
        h2_price = market_data.h2_price or 0.0
        h2_sales_revenue = h2_production * h2_price
        
        # 탄소 감축 가치 (원)
        # carbon_credit_price_ton은 원/tCO2eq이므로 kg 단위로 변환
        carbon_price_ton = env_indicator.carbon_credit_price_ton or 0.0
        carbon_price_per_kg = carbon_price_ton / 1000.0
        benchmark_emission = self.env.benchmark_emission_factor or 9.1
        carbon_reduction_kg = h2_production * benchmark_emission
        carbon_value = carbon_reduction_kg * carbon_price_per_kg
        
        # 정부 보조금
        green_h2_subsidy = self.env.green_h2_subsidy or 0.0
        subsidy_revenue = h2_production * green_h2_subsidy
        
        total_h2_benefit = h2_sales_revenue + carbon_value + subsidy_revenue
        
        # 3. 비용 계산
        water_cost_per_kg = self.sys.water_cost_per_kg or 0.0
        water_cost = h2_production * water_cost_per_kg
        maintenance_cost = self.sys.maintenance_cost_per_hour or 0.0
        startup_cost = self.sys.startup_cost or 0.0
        total_cost = water_cost + maintenance_cost + startup_cost
        
        # 4. 전력 판매 수익 (기회비용)
        smp_price = market_data.smp_price or 0.0
        # MW를 kWh로 변환 (1시간 기준)
        power_sell_revenue = usable_mw * 1000.0 * smp_price
        
        # 5. 최종 판단
        net_profit_h2 = total_h2_benefit - total_cost
        
        if net_profit_h2 > power_sell_revenue and net_profit_h2 > 0:
            action = "PRODUCE_H2"
            expected_profit = net_profit_h2
        elif power_sell_revenue > 0:
            action = "SELL_POWER"
            expected_profit = power_sell_revenue
        else:
            action = "IDLE"
            expected_profit = 0.0
        
        return {
            "action": action,
            "expected_profit": round(expected_profit, 2),
            "h2_production_kg": round(h2_production, 2),
            "carbon_reduction_kg": round(carbon_reduction_kg, 2),
            "usable_mw": round(usable_mw, 2),
            "h2_sales_revenue": round(h2_sales_revenue, 2),
            "carbon_value": round(carbon_value, 2),
            "subsidy_revenue": round(subsidy_revenue, 2),
            "power_sell_revenue": round(power_sell_revenue, 2),
            "total_cost": round(total_cost, 2),
            "smp_price": smp_price,
            "h2_price": h2_price,
            "surplus_mw": surplus_mw,
            "carbon_credit_price": carbon_price_ton,
        }
