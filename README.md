# BionicPRO - Система отчетности для бионических протезов

## Описание проекта

BionicPRO - это система управления бионическими протезами с функцией генерации отчетов. Проект включает в себя безопасную аутентификацию с использованием OAuth 2.0 + PKCE и интеграцию с Keycloak.

## Архитектура безопасности

Проект реализует следующие архитектурные решения:
- OAuth 2.0 Authorization Code Flow с PKCE (Proof Key for Code Exchange)
- Интеграция с Keycloak для управления идентификацией
- Поддержка Identity Brokering для внешних IdP
- Локальное хранение пользовательских данных

## Требования

- Docker и Docker Compose
- Node.js 16+ (для локальной разработки фронтенда)
- Браузер с поддержкой современных веб-стандартов

## Быстрый старт

### 1. Запуск всех сервисов

```bash
# Запуск Keycloak, PostgreSQL и Frontend
docker-compose up -d
```

Это запустит:
- **Keycloak** на http://localhost:8080
- **Frontend** на http://localhost:3000
- **PostgreSQL** (для Keycloak) на порту 5433

### 2. Доступ к системам

#### Keycloak Admin Console
- URL: http://localhost:8080
- Username: `admin`
- Password: `admin`

#### Frontend приложение
- URL: http://localhost:3000

### 3. Тестовые пользователи

Система настроена с несколькими тестовыми пользователями:

| Username | Password | Role | Описание |
|----------|----------|------|----------|
| user1 | password123 | user | Обычный пользователь |
| user2 | password123 | user | Обычный пользователь |
| admin1 | admin123 | administrator | Администратор |
| prothetic1 | prothetic123 | prothetic_user | Пользователь протеза 1 |
| prothetic2 | prothetic123 | prothetic_user | Пользователь протеза 2 |
| prothetic3 | prothetic123 | prothetic_user | Пользователь протеза 3 |

## Тестирование PKCE Flow

### Автоматическая проверка PKCE

1. Откройте http://localhost:3000
2. Нажмите "Войти в систему"
3. Откройте Developer Tools (F12) → Network tab
4. Войдите с учетными данными (например, prothetic1 / prothetic123)
5. Проверьте запросы к Keycloak:

#### Запрос к `/authorize` должен содержать:
```
code_challenge: <base64url encoded string>
code_challenge_method: S256
```

#### Запрос к `/token` должен содержать:
```
code_verifier: <original random string>
```

### Ручная проверка PKCE в Keycloak

1. Зайдите в Keycloak Admin Console (http://localhost:8080)
2. Перейдите в Realm: `reports-realm`
3. Выберите Clients → `reports-frontend`
4. Проверьте настройки:
   - Access Type: `public`
   - Standard Flow Enabled: `ON`
   - Implicit Flow Enabled: `OFF`
   - Direct Access Grants Enabled: `OFF`
   - Advanced Settings → Proof Key for Code Exchange Code Challenge Method: `S256`

### Проверка безопасности

#### 1. Токены не доступны JavaScript
```javascript
// Открыть консоль браузера на http://localhost:3000 после входа
console.log(document.cookie); // Session cookie будет HttpOnly (не виден)
console.log(localStorage); // Пуст (токены не хранятся)
console.log(sessionStorage); // Пуст (токены не хранятся)
```

#### 2. PKCE параметры в запросах
Используйте браузерные DevTools для проверки:
- Network Tab → Фильтр: "auth"
- Найдите параметры `code_challenge` и `code_challenge_method=S256`

#### 3. Защита от XSS
Токены никогда не попадают в браузер - они обрабатываются только Keycloak JS adapter.

## Разработка

### Локальный запуск Frontend

```bash
cd frontend
npm install
npm start
```

Frontend будет доступен на http://localhost:3000

### Переменные окружения

Frontend использует следующие переменные окружения:

```env
REACT_APP_API_URL=http://localhost:8000
REACT_APP_KEYCLOAK_URL=http://localhost:8080
REACT_APP_KEYCLOAK_REALM=reports-realm
REACT_APP_KEYCLOAK_CLIENT_ID=reports-frontend
```

### PKCE Flow

```
1. User → Frontend: Click "Login"
2. Frontend → Keycloak: Generate code_verifier & code_challenge
3. Keycloak → User: Show login form
4. User → Keycloak: Enter credentials
5. Keycloak → Frontend: Return authorization code
6. Frontend → Keycloak: Exchange code + code_verifier for tokens
7. Keycloak: Validate code_challenge matches code_verifier
8. Keycloak → Frontend: Return access_token & refresh_token
9. Frontend: Store tokens securely (managed by Keycloak adapter)
```

## Безопасность

### Реализованные меры безопасности

1. **PKCE (Proof Key for Code Exchange)**
   - Защита от перехвата authorization code
   - SHA256 хеширование code_challenge
   - Валидация code_verifier при обмене на токен

2. **Безопасное хранение токенов**
   - Токены управляются Keycloak JS adapter
   - Не хранятся в localStorage/sessionStorage
   - HttpOnly cookies для сессий

3. **Защита от XSS**
   - Токены не доступны JavaScript
   - Content Security Policy
   - Escape пользовательского ввода

4. **HTTPS Only**
   - Все соединения через HTTPS в production
   - Secure flag для cookies

5. **Short-lived tokens**
   - Access token: 5-15 минут
   - Refresh token rotation
   - Automatic token renewal
