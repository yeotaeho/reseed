"""
CSV 파일에서 특정 컬럼만 추출하는 서비스
설비용량, 발전원, 광역지역, 세부지역 컬럼만 남기고 나머지 삭제
세부지역별로 설비용량 합산 기능 포함
"""
import csv
import logging
from pathlib import Path
from typing import List, Dict
from collections import defaultdict

logger = logging.getLogger(__name__)

def extract_columns_from_csv(
    input_file_path: str,
    output_file_path: str = None,
    columns_to_keep: List[str] = None
) -> str:
    """
    CSV 파일에서 특정 컬럼만 추출하여 새로운 파일로 저장
    
    Args:
        input_file_path: 입력 CSV 파일 경로
        output_file_path: 출력 CSV 파일 경로 (None이면 입력 파일명에 '_extracted' 추가)
        columns_to_keep: 남길 컬럼명 리스트 (기본값: ['설비용량', '발전원', '광역지역', '세부지역'])
    
    Returns:
        출력 파일 경로
    """
    if columns_to_keep is None:
        columns_to_keep = ['설비용량', '발전원', '광역지역', '세부지역']
    
    input_path = Path(input_file_path)
    if not input_path.exists():
        raise FileNotFoundError(f"입력 파일을 찾을 수 없습니다: {input_file_path}")
    
    # 출력 파일 경로 설정
    if output_file_path is None:
        output_path = input_path.parent / f"{input_path.stem}_extracted{input_path.suffix}"
    else:
        output_path = Path(output_file_path)
    
    logger.info(f"CSV 파일 컬럼 추출 시작: {input_path}")
    logger.info(f"남길 컬럼: {columns_to_keep}")
    
    try:
        # CSV 파일 읽기
        with open(input_path, 'r', encoding='utf-8-sig', newline='') as infile:
            reader = csv.DictReader(infile)
            
            # 헤더 확인
            headers = reader.fieldnames
            if headers is None:
                raise ValueError("CSV 파일에 헤더가 없습니다.")
            
            logger.info(f"원본 컬럼: {list(headers)}")
            
            # 남길 컬럼이 모두 존재하는지 확인
            missing_columns = [col for col in columns_to_keep if col not in headers]
            if missing_columns:
                raise ValueError(f"다음 컬럼을 찾을 수 없습니다: {missing_columns}")
            
            # 데이터 읽기 및 필터링
            filtered_rows = []
            for row in reader:
                filtered_row = {col: row.get(col, '') for col in columns_to_keep}
                filtered_rows.append(filtered_row)
            
            logger.info(f"추출된 행 수: {len(filtered_rows)}")
        
        # 필터링된 데이터를 새 파일로 저장
        with open(output_path, 'w', encoding='utf-8-sig', newline='') as outfile:
            writer = csv.DictWriter(outfile, fieldnames=columns_to_keep)
            writer.writeheader()
            writer.writerows(filtered_rows)
        
        logger.info(f"✅ 컬럼 추출 완료: {output_path}")
        logger.info(f"남은 컬럼: {columns_to_keep}")
        
        return str(output_path)
    
    except Exception as e:
        logger.error(f"❌ 컬럼 추출 실패: {str(e)}")
        raise


def aggregate_by_region(
    input_file_path: str,
    output_file_path: str = None,
    group_by_column: str = '세부지역',
    sum_column: str = '설비용량'
) -> str:
    """
    CSV 파일에서 특정 컬럼 기준으로 그룹화하고 합산
    
    Args:
        input_file_path: 입력 CSV 파일 경로
        output_file_path: 출력 CSV 파일 경로 (None이면 입력 파일명에 '_aggregated' 추가)
        group_by_column: 그룹화할 컬럼명 (기본값: '세부지역')
        sum_column: 합산할 컬럼명 (기본값: '설비용량')
    
    Returns:
        출력 파일 경로
    """
    input_path = Path(input_file_path)
    if not input_path.exists():
        raise FileNotFoundError(f"입력 파일을 찾을 수 없습니다: {input_file_path}")
    
    # 출력 파일 경로 설정
    if output_file_path is None:
        output_path = input_path.parent / f"{input_path.stem}_aggregated{input_path.suffix}"
    else:
        output_path = Path(output_file_path)
    
    logger.info(f"CSV 파일 그룹화 및 합산 시작: {input_path}")
    logger.info(f"그룹화 컬럼: {group_by_column}, 합산 컬럼: {sum_column}")
    
    try:
        # CSV 파일 읽기
        with open(input_path, 'r', encoding='utf-8-sig', newline='') as infile:
            reader = csv.DictReader(infile)
            
            # 헤더 확인
            headers = reader.fieldnames
            if headers is None:
                raise ValueError("CSV 파일에 헤더가 없습니다.")
            
            logger.info(f"원본 컬럼: {list(headers)}")
            
            # 필수 컬럼 확인
            if group_by_column not in headers:
                raise ValueError(f"그룹화 컬럼을 찾을 수 없습니다: {group_by_column}")
            if sum_column not in headers:
                raise ValueError(f"합산 컬럼을 찾을 수 없습니다: {sum_column}")
            
            # 세부지역별로 데이터 그룹화 및 합산
            aggregated_data = defaultdict(lambda: {
                sum_column: 0.0,
                '발전원': '',
                '광역지역': ''
            })
            
            row_count = 0
            skipped_count = 0
            
            for row in reader:
                row_count += 1
                
                # 세부지역이 비어있거나 합계 행인 경우 건너뛰기
                region = row.get(group_by_column, '').strip()
                if not region or region == '':
                    skipped_count += 1
                    continue
                
                # 설비용량 파싱 (숫자로 변환)
                try:
                    capacity = float(row.get(sum_column, 0) or 0)
                except (ValueError, TypeError):
                    logger.warning(f"행 {row_count}: 설비용량을 숫자로 변환할 수 없습니다: {row.get(sum_column)}")
                    skipped_count += 1
                    continue
                
                # 그룹화 및 합산
                if region not in aggregated_data:
                    # 첫 번째 값으로 발전원, 광역지역 저장
                    aggregated_data[region]['발전원'] = row.get('발전원', '').strip()
                    aggregated_data[region]['광역지역'] = row.get('광역지역', '').strip()
                    aggregated_data[region][sum_column] = 0.0
                
                aggregated_data[region][sum_column] += capacity
            
            logger.info(f"처리된 행 수: {row_count}, 건너뛴 행 수: {skipped_count}")
            logger.info(f"그룹화된 세부지역 수: {len(aggregated_data)}")
            
            # 결과를 리스트로 변환 (정렬: 세부지역 기준)
            result_rows = []
            for region in sorted(aggregated_data.keys()):
                data = aggregated_data[region]
                result_row = {
                    group_by_column: region,
                    '발전원': data['발전원'],
                    '광역지역': data['광역지역'],
                    sum_column: data[sum_column]
                }
                result_rows.append(result_row)
            
            # 결과를 새 파일로 저장
            output_columns = [group_by_column, '발전원', '광역지역', sum_column]
            with open(output_path, 'w', encoding='utf-8-sig', newline='') as outfile:
                writer = csv.DictWriter(outfile, fieldnames=output_columns)
                writer.writeheader()
                writer.writerows(result_rows)
            
            logger.info(f"✅ 그룹화 및 합산 완료: {output_path}")
            logger.info(f"총 {len(result_rows)}개의 세부지역 그룹 생성")
            
            return str(output_path)
    
    except Exception as e:
        logger.error(f"❌ 그룹화 및 합산 실패: {str(e)}")
        raise


def extract_solar_power_data():
    """
    태양광 발전기 현황 CSV 파일에서 필요한 컬럼만 추출
    """
    # 프로젝트 루트 경로 계산
    current_dir = Path(__file__).parent.parent.parent.parent.parent
    input_file = current_dir / "app" / "data" / "HOME_발전설비_발전기별_발전기현황 태양광.csv"
    
    columns_to_keep = ['설비용량', '발전원', '광역지역', '세부지역']
    
    return extract_columns_from_csv(
        input_file_path=str(input_file),
        columns_to_keep=columns_to_keep
    )


def aggregate_solar_power_by_region():
    """
    태양광 발전기 현황 CSV 파일에서 세부지역별로 설비용량 합산
    """
    # 프로젝트 루트 경로 계산
    current_dir = Path(__file__).parent.parent.parent.parent.parent
    input_file = current_dir / "app" / "data" / "HOME_발전설비_발전기별_발전기현황 태양광_extracted.csv"
    
    return aggregate_by_region(
        input_file_path=str(input_file),
        group_by_column='세부지역',
        sum_column='설비용량'
    )


if __name__ == "__main__":
    # 로깅 설정
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 실행
    try:
        # 세부지역별 설비용량 합산
        output_file = aggregate_solar_power_by_region()
        print(f"\n✅ 세부지역별 합산 완료: {output_file}")
    except Exception as e:
        print(f"\n❌ 오류 발생: {str(e)}")
        import traceback
        traceback.print_exc()

