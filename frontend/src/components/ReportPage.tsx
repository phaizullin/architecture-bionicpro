import React, { useState } from 'react';
import { useKeycloak } from '@react-keycloak/web';

const ReportPage: React.FC = () => {
  const { keycloak, initialized } = useKeycloak();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const downloadReport = async () => {
    if (!keycloak?.token) {
      setError('Not authenticated');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setSuccess(null);

      const response = await fetch(`${process.env.REACT_APP_API_URL}/api/v1/reports/latest`, {
        headers: {
          'Authorization': `Bearer ${keycloak.token}`
        }
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail?.message || `HTTP error! status: ${response.status}`);
      }

      const report = await response.json();
      
      // Display success message with report info
      setSuccess(
        `✅ Отчет получен успешно!\n\n` +
        `📅 Дата: ${report.report_date}\n` +
        `⏱️ Активных часов: ${report.total_active_hours.toFixed(1)} ч\n` +
        `🔋 Уровень батареи: ${report.avg_battery_level.toFixed(1)}%\n` +
        `📊 Эффективность: ${report.usage_efficiency.toFixed(1)}%\n` +
        `🔧 Оценка состояния: ${report.maintenance_score.toFixed(1)}/100`
      );
      
      console.log('Full report:', report);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    keycloak.logout();
  };

  if (!initialized) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-100">
        <div className="text-xl">Loading authentication...</div>
      </div>
    );
  }

  if (!keycloak.authenticated) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="p-8 bg-white rounded-lg shadow-xl max-w-md text-center">
          <h1 className="text-3xl font-bold mb-4 text-gray-800">BionicPRO</h1>
          <p className="text-gray-600 mb-6">
            Система отчетности для бионических протезов
          </p>
          <button
            onClick={() => keycloak.login()}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-semibold shadow-md"
          >
            Войти в систему
          </button>
          <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
            <p className="text-sm text-green-800 font-semibold">🔒 Защищено с помощью PKCE</p>
            <p className="text-xs text-green-700 mt-1">
              OAuth 2.0 Authorization Code Flow с Proof Key for Code Exchange
            </p>
          </div>
        </div>
      </div>
    );
  }

  // Get user info from token
  const username = keycloak.tokenParsed?.preferred_username || 'Unknown User';
  const email = keycloak.tokenParsed?.email || '';
  const name = keycloak.tokenParsed?.name || username;

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex justify-between items-center">
            <div>
              <h1 className="text-3xl font-bold text-gray-800">BionicPRO Reports</h1>
              <p className="text-gray-600 mt-1">Панель отчетности</p>
            </div>
            <div className="flex items-center gap-4">
              <div className="text-right">
                <p className="font-semibold text-gray-800">{name}</p>
                <p className="text-sm text-gray-600">{email}</p>
              </div>
              <button
                onClick={handleLogout}
                className="px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors"
              >
                Выйти
              </button>
            </div>
          </div>
        </div>

        {/* Security Info */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex items-center gap-3">
            <div className="text-green-600 text-2xl">🔒</div>
            <div>
              <h3 className="font-semibold text-gray-800">Безопасное подключение</h3>
              <p className="text-sm text-gray-600">
                Аутентификация с использованием OAuth 2.0 + PKCE (Proof Key for Code Exchange)
              </p>
            </div>
          </div>
        </div>

        {/* Main Content */}
        <div className="bg-white rounded-lg shadow-md p-8">
          <h2 className="text-2xl font-bold mb-6 text-gray-800">Отчеты о работе протеза</h2>
          
          <div className="mb-6">
            <p className="text-gray-700 mb-4">
              Получите подробный отчет о работе вашего бионического протеза, включая:
            </p>
            <ul className="list-disc list-inside text-gray-600 space-y-2 mb-6">
              <li>Статистика использования</li>
              <li>Данные телеметрии</li>
              <li>Анализ производительности</li>
              <li>Рекомендации по настройке</li>
            </ul>
          </div>

          <button
            onClick={downloadReport}
            disabled={loading}
            className={`px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-semibold shadow-md ${
              loading ? 'opacity-50 cursor-not-allowed' : ''
            }`}
          >
            {loading ? 'Генерация отчета...' : 'Скачать отчет'}
          </button>

          {error && (
            <div className="mt-4 p-4 bg-red-100 border border-red-300 text-red-700 rounded-lg">
              <strong>Ошибка:</strong> {error}
            </div>
          )}

          {success && (
            <div className="mt-4 p-4 bg-green-100 border border-green-300 text-green-700 rounded-lg">
              <strong>Успешно:</strong> {success}
            </div>
          )}
        </div>

        {/* User Token Info (for debugging) */}
        {process.env.NODE_ENV === 'development' && keycloak.tokenParsed && (
          <div className="bg-white rounded-lg shadow-md p-6 mt-6">
            <h3 className="font-semibold text-gray-800 mb-3">Debug Info (Development Only)</h3>
            <div className="text-xs bg-gray-100 p-4 rounded overflow-auto">
              <p><strong>Username:</strong> {username}</p>
              <p><strong>Email:</strong> {email}</p>
              <p><strong>Roles:</strong> {keycloak.tokenParsed.realm_access?.roles?.join(', ')}</p>
              <p><strong>Token Expires:</strong> {new Date((keycloak.tokenParsed.exp || 0) * 1000).toLocaleString()}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ReportPage;