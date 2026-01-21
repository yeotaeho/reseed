import axios from 'axios';
import { WeatherData } from '@/lib/mockData/energy';

// 기상청 API 응답 타입
interface KMAItem {
  baseDate: string;
  baseTime: string;
  category: string;
  fcstDate: string;
  fcstTime: string;
  fcstValue: string;
  nx: number;
  ny: number;
}

interface KMAResponse {
  response: {
    header: {
      resultCode: string;
      resultMsg: string;
    };
    body: {
      dataType: string;
      items: {
        item: KMAItem[];
      };
      totalCount: number;
    };
  };
}

// 기상청 API 설정
const KMA_BASE_URL = process.env.NEXT_PUBLIC_KMA_BASE_URL || 'http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0';
const KMA_SERVICE_KEY = process.env.NEXT_PUBLIC_KMA_SERVICE_KEY || '';
const KMA_NX = parseInt(process.env.NEXT_PUBLIC_KMA_NX || '60'); // 기본값: 서울
const KMA_NY = parseInt(process.env.NEXT_PUBLIC_KMA_NY || '127');

/**
 * 기상청 API에서 현재 시간 기준으로 가장 가까운 base_time 찾기
 * 기상청은 3시간마다 예보를 발표 (02, 05, 08, 11, 14, 17, 20, 23시)
 */
function getBaseTime(): { baseDate: string; baseTime: string } {
  const now = new Date();
  const currentHour = now.getHours();
  
  // 발표 시각 배열 (오름차순)
  const baseTimes = [2, 5, 8, 11, 14, 17, 20, 23];
  
  // 현재 시간보다 작거나 같은 가장 가까운 발표 시각 찾기
  let baseTime = 23; // 기본값: 전날 23시
  let baseDate = new Date(now);
  baseDate.setDate(baseDate.getDate() - 1); // 전날로 설정
  
  for (let i = baseTimes.length - 1; i >= 0; i--) {
    if (currentHour >= baseTimes[i]) {
      baseTime = baseTimes[i];
      baseDate = new Date(now); // 오늘로 설정
      break;
    }
  }
  
  // 날짜 포맷: YYYYMMDD
  const year = baseDate.getFullYear();
  const month = String(baseDate.getMonth() + 1).padStart(2, '0');
  const day = String(baseDate.getDate()).padStart(2, '0');
  const formattedDate = `${year}${month}${day}`;
  
  // 시간 포맷: HHmm
  const formattedTime = String(baseTime).padStart(2, '0') + '00';
  
  return {
    baseDate: formattedDate,
    baseTime: formattedTime,
  };
}

/**
 * 기상청 API에서 단기예보 데이터 가져오기
 */
export async function fetchKMAWeatherData(
  nx: number = KMA_NX,
  ny: number = KMA_NY
): Promise<WeatherData | null> {
  // API 키가 없으면 null 반환 (Mock 데이터 사용)
  if (!KMA_SERVICE_KEY || KMA_SERVICE_KEY === '' || KMA_SERVICE_KEY === 'your_api_key_here') {
    console.warn('⚠️ 기상청 API 키가 설정되지 않았습니다. Mock 데이터를 사용합니다.');
    return null;
  }

  console.log('🌤️ 기상청 API 호출 시작...', { nx, ny, baseUrl: KMA_BASE_URL });

  try {
    const { baseDate, baseTime } = getBaseTime();
    
    const apiUrl = `${KMA_BASE_URL}/getVilageFcst`;
    const params = {
      serviceKey: KMA_SERVICE_KEY,
      pageNo: 1,
      numOfRows: 100,
      dataType: 'JSON',
      base_date: baseDate,
      base_time: baseTime,
      nx: nx,
      ny: ny,
    };

    console.log('📡 API 요청:', { baseDate, baseTime, nx, ny });
    
    const response = await axios.get<KMAResponse>(apiUrl, { params });

    // 응답 검증
    const resultCode = response.data.response.header.resultCode;
    const resultMsg = response.data.response.header.resultMsg;
    
    if (resultCode !== '00') {
      console.error('❌ 기상청 API 오류:', { resultCode, resultMsg });
      throw new Error(`기상청 API 오류 (${resultCode}): ${resultMsg}`);
    }

    console.log('✅ 기상청 API 응답 성공:', {
      totalCount: response.data.response.body.totalCount,
      itemsCount: response.data.response.body.items.item.length
    });

    const items = response.data.response.body.items.item;
    
    // 현재 시간(fcstTime)에 해당하는 데이터 찾기
    const now = new Date();
    const currentHour = String(now.getHours()).padStart(2, '0') + '00';
    const currentDate = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}`;
    
    // 현재 시간에 가장 가까운 데이터 필터링
    const currentItems = items.filter(
      (item) => item.fcstDate === currentDate && item.fcstTime === currentHour
    );

    if (currentItems.length === 0) {
      // 현재 시간 데이터가 없으면 가장 가까운 미래 데이터 사용
      const futureItems = items.filter(
        (item) => item.fcstDate >= currentDate && item.fcstTime >= currentHour
      );
      if (futureItems.length === 0) {
        throw new Error('기상청 API에서 데이터를 찾을 수 없습니다.');
      }
      return parseKMAItems(futureItems.slice(0, 10)); // 처음 10개 항목 사용
    }

    const weatherData = parseKMAItems(currentItems);
    console.log('📊 파싱된 기상 데이터:', weatherData);
    return weatherData;
  } catch (error: any) {
    console.error('❌ 기상청 API 호출 실패:', {
      message: error.message,
      response: error.response?.data,
      status: error.response?.status,
    });
    return null; // 에러 시 null 반환하여 Mock 데이터 사용
  }
}

/**
 * 기상청 API 응답 데이터를 WeatherData 형식으로 변환
 */
function parseKMAItems(items: KMAItem[]): WeatherData {
  // 카테고리별로 데이터 매핑
  const dataMap: Record<string, string> = {};
  items.forEach((item) => {
    dataMap[item.category] = item.fcstValue;
  });

  // 기온 (℃)
  const temperature = parseFloat(dataMap['TMP'] || '20');
  
  // 습도 (%)
  const humidity = parseFloat(dataMap['REH'] || '50');
  
  // 하늘상태 (1:맑음, 3:구름많음, 4:흐림)
  const skyCode = parseInt(dataMap['SKY'] || '1');
  
  // 강수형태 (0:없음, 1:비, 2:비/눈, 3:눈, 4:소나기)
  const ptyCode = parseInt(dataMap['PTY'] || '0');
  
  // 강수확률 (%)
  const pop = parseFloat(dataMap['POP'] || '0');
  
  // 풍속 (m/s)
  const windSpeed = parseFloat(dataMap['WSD'] || '5');
  
  // 풍향 (deg) - 일사량 계산에 사용 가능
  const windDirection = parseFloat(dataMap['VEC'] || '0');

  // 일사량 추정 (하늘상태와 시간대 기반)
  // 실제 일사량은 별도 API가 필요하지만, 하늘상태로 추정 가능
  const now = new Date();
  const hour = now.getHours();
  let solarIrradiance = 0;
  
  if (hour >= 6 && hour <= 18) {
    // 낮 시간대
    const baseIrradiance = 800; // 최대 일사량 기준
    const hourFactor = Math.sin(((hour - 6) / 12) * Math.PI); // 6시~18시 사이 사인 곡선
    const skyFactor = skyCode === 1 ? 1.0 : skyCode === 3 ? 0.6 : 0.3; // 하늘상태에 따른 감소
    
    solarIrradiance = Math.round(baseIrradiance * hourFactor * skyFactor);
  }
  
  // 구름량 추정 (하늘상태 기반)
  let cloudCover = 0;
  if (skyCode === 1) cloudCover = 10 + Math.random() * 10; // 맑음: 10-20%
  else if (skyCode === 3) cloudCover = 50 + Math.random() * 20; // 구름많음: 50-70%
  else cloudCover = 80 + Math.random() * 20; // 흐림: 80-100%
  
  // 강수량 (강수형태와 강수확률 기반 추정)
  let precipitation = 0;
  if (ptyCode > 0 && pop > 50) {
    // 강수가 있고 확률이 50% 이상이면 강수량 추정
    precipitation = (pop / 100) * (ptyCode === 1 ? 5 : ptyCode === 2 ? 3 : ptyCode === 3 ? 2 : 8);
  }

  return {
    windSpeed: Math.round(windSpeed * 10) / 10, // 소수점 1자리
    solarIrradiance: Math.round(solarIrradiance), // 정수
    cloudCover: Math.round(cloudCover * 10) / 10, // 소수점 1자리
    precipitation: Math.round(precipitation * 10) / 10, // 소수점 1자리
    temperature: Math.round(temperature * 10) / 10, // 소수점 1자리
  };
}

/**
 * 기상청 API 상태 확인
 */
export function isKMAAPIAvailable(): boolean {
  return KMA_SERVICE_KEY !== '' && KMA_SERVICE_KEY !== undefined;
}
