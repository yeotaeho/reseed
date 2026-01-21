'use client';

import { useEffect, useRef, useState } from 'react';
import { FacilityLocation } from '@/lib/mockData/dashboard';

declare global {
  interface Window {
    kakao: any;
  }
}

interface KakaoMapProps {
  facilities: FacilityLocation[];
  center?: { lat: number; lng: number };
  zoom?: number;
  height?: string;
}

export default function KakaoMap({ 
  facilities, 
  center = { lat: 37.5665, lng: 126.9780 }, // 서울 기본값
  zoom = 7,
  height = '500px'
}: KakaoMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<any>(null);
  const [markers, setMarkers] = useState<any[]>([]);
  const [isLoaded, setIsLoaded] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  // 카카오맵 API 스크립트 로드
  useEffect(() => {
    const apiKey = process.env.NEXT_PUBLIC_KAKAO_MAP_API_KEY;
    
    if (!apiKey) {
      setLoadError('카카오맵 API 키가 설정되지 않았습니다.');
      return;
    }

    // 이미 스크립트가 로드되어 있는지 확인
    if (window.kakao && window.kakao.maps) {
      setIsLoaded(true);
      setLoadError(null);
      return;
    }

    // 이미 스크립트 태그가 있는지 확인
    const existingScript = document.querySelector(`script[src*="dapi.kakao.com"]`);
    if (existingScript) {
      // 스크립트가 이미 있으면 로드 대기
      let attempts = 0;
      const maxAttempts = 50; // 5초 대기
      const checkKakao = setInterval(() => {
        attempts++;
        if (window.kakao && window.kakao.maps) {
          window.kakao.maps.load(() => {
            setIsLoaded(true);
            setLoadError(null);
          });
          clearInterval(checkKakao);
        } else if (attempts >= maxAttempts) {
          setLoadError('카카오맵 API 로드 시간 초과');
          clearInterval(checkKakao);
        }
      }, 100);
      return () => clearInterval(checkKakao);
    }

    const script = document.createElement('script');
    script.src = `https://dapi.kakao.com/v2/maps/sdk.js?appkey=${apiKey}&autoload=false`;
    script.async = true;
    script.onload = () => {
      if (window.kakao && window.kakao.maps) {
        window.kakao.maps.load(() => {
          setIsLoaded(true);
          setLoadError(null);
        });
      } else {
        setLoadError('카카오맵 API 객체를 찾을 수 없습니다. API 키를 확인해주세요.');
      }
    };
    script.onerror = (error) => {
      const errorMsg = '카카오맵 API 스크립트 로드 실패. API 키와 플랫폼 설정을 확인해주세요.';
      console.error(errorMsg, error);
      setLoadError(errorMsg);
    };
    document.head.appendChild(script);

    return () => {
      // 스크립트 제거는 하지 않음 (다른 컴포넌트에서도 사용할 수 있음)
    };
  }, []);

  // 지도 초기화
  useEffect(() => {
    if (!isLoaded || !mapRef.current || !window.kakao || !window.kakao.maps) return;

    const container = mapRef.current;
    const options = {
      center: new window.kakao.maps.LatLng(center.lat, center.lng),
      level: zoom,
    };

    const mapInstance = new window.kakao.maps.Map(container, options);
    setMap(mapInstance);
  }, [isLoaded, center.lat, center.lng, zoom]);

  // 마커 생성
  useEffect(() => {
    if (!map || !window.kakao || !window.kakao.maps) return;

    // 기존 마커 제거
    markers.forEach(marker => marker.setMap(null));
    const newMarkers: any[] = [];
    const infoWindows: any[] = [];

    // 타입별 마커 이미지 색상
    const typeColors: { [key: string]: string } = {
      wind: '#3b82f6',      // 파란색
      solar: '#eab308',    // 노란색
      biochar: '#22c55e',  // 초록색
      hydrogen: '#a855f7', // 보라색
      re100: '#6b7280',    // 회색
    };

    const typeLabels: { [key: string]: string } = {
      wind: '풍력',
      solar: '태양광',
      biochar: '바이오차',
      hydrogen: '수소',
      re100: 'RE100',
    };

    facilities.forEach((facility) => {
      // 커스텀 마커 이미지 생성
      const imageSrc = `data:image/svg+xml;base64,${btoa(`
        <svg width="32" height="32" xmlns="http://www.w3.org/2000/svg">
          <circle cx="16" cy="16" r="14" fill="${typeColors[facility.type] || '#6b7280'}" stroke="white" stroke-width="3"/>
          <circle cx="16" cy="16" r="8" fill="white"/>
        </svg>
      `)}`;
      
      const imageSize = new window.kakao.maps.Size(32, 32);
      const imageOption = { offset: new window.kakao.maps.Point(16, 16) };
      const markerImage = new window.kakao.maps.MarkerImage(imageSrc, imageSize, imageOption);

      // 마커 생성
      const marker = new window.kakao.maps.Marker({
        position: new window.kakao.maps.LatLng(
          facility.location.lat,
          facility.location.lng
        ),
        image: markerImage,
        map: map,
        title: facility.name,
      });

      // 정보창 내용 생성
      const infoContent = `
        <div style="
          padding: 12px;
          min-width: 200px;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        ">
          <h3 style="
            margin: 0 0 8px 0;
            font-size: 16px;
            font-weight: 600;
            color: #111827;
          ">${facility.name}</h3>
          <div style="
            display: inline-block;
            padding: 4px 8px;
            background-color: ${typeColors[facility.type] || '#6b7280'}20;
            color: ${typeColors[facility.type] || '#6b7280'};
            border-radius: 4px;
            font-size: 12px;
            font-weight: 500;
            margin-bottom: 8px;
          ">
            ${typeLabels[facility.type] || facility.type}
          </div>
          ${facility.capacity ? `
            <div style="
              margin: 8px 0;
              font-size: 14px;
              color: #6b7280;
            ">
              용량: <strong>${facility.capacity} MW</strong>
            </div>
          ` : ''}
          <div style="
            margin: 8px 0;
            font-size: 12px;
            color: #9ca3af;
          ">
            위치: ${facility.location.lat.toFixed(4)}°N, ${facility.location.lng.toFixed(4)}°E
          </div>
          ${facility.floodRisk ? `
            <div style="
              margin-top: 8px;
              padding: 4px 8px;
              background-color: ${
                facility.floodRisk === 'high' ? '#fee2e2' : 
                facility.floodRisk === 'medium' ? '#fef3c7' : 
                '#d1fae5'
              };
              color: ${
                facility.floodRisk === 'high' ? '#991b1b' : 
                facility.floodRisk === 'medium' ? '#92400e' : 
                '#065f46'
              };
              border-radius: 4px;
              font-size: 12px;
              font-weight: 500;
            ">
              침수위험: ${facility.floodRisk === 'high' ? '높음' : facility.floodRisk === 'medium' ? '중간' : '낮음'}
            </div>
          ` : ''}
        </div>
      `;

      // 정보창 생성
      const infoWindow = new window.kakao.maps.InfoWindow({
        content: infoContent,
        removable: true,
      });

      // 마커 클릭 이벤트
      window.kakao.maps.event.addListener(marker, 'click', () => {
        // 다른 정보창 닫기
        infoWindows.forEach(iw => iw.close());
        infoWindow.open(map, marker);
      });

      newMarkers.push(marker);
      infoWindows.push(infoWindow);
    });

    setMarkers(newMarkers);

    // 모든 마커가 보이도록 지도 범위 조정
    if (facilities.length > 0 && newMarkers.length > 0) {
      const bounds = new window.kakao.maps.LatLngBounds();
      facilities.forEach(facility => {
        bounds.extend(new window.kakao.maps.LatLng(
          facility.location.lat,
          facility.location.lng
        ));
      });
      map.setBounds(bounds);
    }
  }, [map, facilities]);

  const apiKey = process.env.NEXT_PUBLIC_KAKAO_MAP_API_KEY;

  if (!apiKey) {
    return (
      <div className="relative w-full bg-gradient-to-br from-blue-50 to-green-50 rounded-lg border-2 border-blue-200" style={{ height, minHeight: '400px' }}>
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-center z-10 p-4">
            <div className="animate-pulse mb-4">
              <div className="w-16 h-16 bg-blue-200 rounded-full mx-auto"></div>
            </div>
            <p className="text-gray-700 font-semibold text-base mb-1">지도 로딩 준비 중</p>
            <p className="text-xs text-gray-600 mb-2">
              카카오맵 API 키가 필요합니다
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="relative w-full" style={{ height }}>
      {!isLoaded && !loadError && (
        <div className="absolute inset-0 flex items-center justify-center bg-gray-50 rounded-lg z-10">
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-2"></div>
            <p className="text-sm text-gray-600">지도 로딩 중...</p>
          </div>
        </div>
      )}
      {loadError && (
        <div className="absolute inset-0 flex items-center justify-center bg-red-50 rounded-lg border-2 border-red-200 z-10">
          <div className="text-center p-4 max-w-md">
            <div className="text-red-600 mb-2">
              <svg className="w-12 h-12 mx-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <p className="text-sm font-semibold text-red-800 mb-1">지도 로드 실패</p>
            <p className="text-xs text-red-600 mb-3">{loadError}</p>
            <div className="text-xs text-gray-600 space-y-1">
              <p>• 카카오 개발자 센터에서 JavaScript 키 확인</p>
              <p>• 플랫폼 설정에서 localhost:3000 등록 확인</p>
              <p>• .env.local 파일의 NEXT_PUBLIC_KAKAO_MAP_API_KEY 확인</p>
            </div>
          </div>
        </div>
      )}
      <div 
        ref={mapRef} 
        className="w-full rounded-lg border-2 border-blue-200"
        style={{ height, minHeight: '400px', display: isLoaded && !loadError ? 'block' : 'none' }}
      />
    </div>
  );
}
