'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Sprout } from 'lucide-react';
import { useUserStore } from '@/store/userStore';

export default function LoginPage() {
  const router = useRouter();
  const { user, isAuthenticated } = useUserStore();

  useEffect(() => {
    // 이미 로그인된 경우 홈으로 리다이렉트
    if (isAuthenticated && user) {
      router.push('/');
    }
  }, [isAuthenticated, user, router]);

  const handleSocialLogin = (provider: 'google' | 'naver' | 'kakao') => {
    // 백엔드 OAuth 시작 엔드포인트로 리다이렉트
    // 백엔드에서 OAuth URL을 반환하거나 직접 리다이렉트합니다
    const backendUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';
    window.location.href = `${backendUrl}/api/user/${provider}/login`;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-seed-50 via-white to-hydrogen-50 flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="flex flex-col items-center mb-12">
          <div className="relative mb-6">
            <Sprout className="h-24 w-24 text-seed-500 animate-leaf-sway" />
            <div className="absolute -top-2 -right-2 w-6 h-6 bg-hydrogen-400 rounded-full animate-pulse"></div>
          </div>
          <h1 className="text-4xl font-bold bg-gradient-to-r from-seed-600 to-hydrogen-500 bg-clip-text text-transparent mb-4">
            RE:SEED
          </h1>
          <p className="text-lg text-gray-600 text-center">
            소셜 로그인으로 시작하세요
          </p>
        </div>

        {/* Social Login Buttons */}
        <div className="space-y-4">
          {/* Google Login */}
          <Button
            onClick={() => handleSocialLogin('google')}
            className="w-full h-14 bg-white text-gray-700 border-2 border-gray-200 hover:bg-gray-50 hover:border-gray-300 shadow-sm transition-all duration-200 flex items-center justify-center gap-3 text-base font-medium"
          >
            <svg className="w-6 h-6" viewBox="0 0 24 24">
              <path
                fill="#4285F4"
                d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
              />
              <path
                fill="#34A853"
                d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
              />
              <path
                fill="#FBBC05"
                d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
              />
              <path
                fill="#EA4335"
                d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
              />
            </svg>
            <span>Google로 로그인</span>
          </Button>

          {/* Naver Login */}
          <Button
            onClick={() => handleSocialLogin('naver')}
            className="w-full h-14 bg-[#03C75A] text-white hover:bg-[#02B350] shadow-sm transition-all duration-200 flex items-center justify-center gap-3 text-base font-medium"
          >
            <svg className="w-6 h-6" viewBox="0 0 24 24" fill="currentColor">
              <path d="M16.273 12.845L7.376 0H0v24h7.726V11.156L16.624 24H24V0h-7.727v12.845z" />
            </svg>
            <span>네이버로 로그인</span>
          </Button>

          {/* Kakao Login */}
          <Button
            onClick={() => handleSocialLogin('kakao')}
            className="w-full h-14 bg-[#FEE500] text-[#000000] hover:bg-[#FDD835] shadow-sm transition-all duration-200 flex items-center justify-center gap-3 text-base font-medium"
          >
            <svg className="w-6 h-6" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 3c5.799 0 10.5 3.664 10.5 8.185 0 4.52-4.701 8.184-10.5 8.184a13.5 13.5 0 0 1-1.727-.11l-4.408 2.883c-.501.265-.678.236-.472-.413l.892-3.678c-2.88-1.46-4.785-3.99-4.785-6.866C1.5 6.664 6.201 3 12 3z" />
            </svg>
            <span>카카오로 로그인</span>
          </Button>
        </div>

        {/* Terms and Conditions */}
        <p className="text-xs text-gray-500 text-center mt-8">
          로그인 시 RE:SEED의 이용약관과 개인정보처리방침에 동의하게 됩니다.
        </p>
      </div>
    </div>
  );
}
