<?php

declare(strict_types=1);

if (!defined('GLPI_ROOT')) {
    include('../../../inc/includes.php');
}

header('Content-Type: application/json; charset=UTF-8');

if (!Session::getLoginUserID()) {
    http_response_code(401);
    echo json_encode(['error' => 'Authentication required.']);
    exit;
}

Session::checkLoginUser();

$method = strtoupper($_SERVER['REQUEST_METHOD'] ?? 'GET');

if (in_array($method, ['POST', 'PATCH', 'DELETE'], true) && !class_exists('Glpi\\Http\\CsrfChecker')) {
    $csrfToken = $_SERVER['HTTP_X_GLPI_CSRF_TOKEN'] ?? ($_POST['_glpi_csrf_token'] ?? '');
    if (!is_string($csrfToken) || $csrfToken === '' || !Session::validateCSRF(['_glpi_csrf_token' => $csrfToken], true)) {
        http_response_code(403);
        echo json_encode(['error' => 'Invalid or missing CSRF token.']);
        exit;
    }
}

$config     = PluginGlpiaiConfig::getConfig();
$backendUrl = trim($config['backend_url']);
$apiKey     = $config['api_key'];

if ($backendUrl === '' || !filter_var($backendUrl, FILTER_VALIDATE_URL)) {
    http_response_code(500);
    echo json_encode(['error' => 'AI backend URL is not configured.']);
    exit;
}

$baseUrl = preg_replace('#/api/glpi-chat/?$#', '', $backendUrl);
if (!is_string($baseUrl) || $baseUrl === $backendUrl) {
    $parsed  = parse_url($backendUrl);
    $scheme  = $parsed['scheme'] ?? 'http';
    $host    = $parsed['host'] ?? 'localhost';
    $port    = isset($parsed['port']) ? ':' . $parsed['port'] : '';
    $baseUrl = $scheme . '://' . $host . $port;
}

$userId   = (int) Session::getLoginUserID();
$username = (string) ($_SESSION['glpiname'] ?? '');
$convId   = isset($_GET['id']) && is_string($_GET['id']) ? trim($_GET['id']) : '';

if ($convId !== '' && !preg_match('/^[a-zA-Z0-9_-]{1,64}$/', $convId)) {
    http_response_code(400);
    echo json_encode(['error' => 'Invalid conversation ID.']);
    exit;
}

$targetUrl = $baseUrl . '/api/conversations';
$body      = null;

if ($method === 'GET') {
    if ($convId !== '') {
        $targetUrl .= '/' . rawurlencode($convId) . '?user_id=' . $userId;
    } else {
        $q = isset($_GET['q']) && is_string($_GET['q']) ? trim($_GET['q']) : '';
        $targetUrl .= '?user_id=' . $userId . '&limit=50';
        if ($q !== '') {
            $targetUrl .= '&q=' . rawurlencode($q);
        }
    }
} elseif ($method === 'POST') {
    $raw     = file_get_contents('php://input');
    $payload = is_string($raw) && $raw !== '' ? json_decode($raw, true) : [];
    if (!is_array($payload)) {
        $payload = [];
    }
    $body = json_encode([
        'user_id'  => $userId,
        'username' => $username,
        'title'    => trim((string) ($payload['title'] ?? 'New Chat')) ?: 'New Chat',
    ], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
} elseif ($method === 'PATCH') {
    if ($convId === '') {
        http_response_code(400);
        echo json_encode(['error' => 'Missing conversation id.']);
        exit;
    }
    $raw     = file_get_contents('php://input');
    $payload = is_string($raw) && $raw !== '' ? json_decode($raw, true) : [];
    $title   = is_array($payload) ? trim((string) ($payload['title'] ?? '')) : '';
    if ($title === '') {
        http_response_code(400);
        echo json_encode(['error' => 'Title cannot be empty.']);
        exit;
    }
    $targetUrl .= '/' . rawurlencode($convId);
    $body       = json_encode([
        'user_id' => $userId,
        'title'   => $title,
    ], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
} elseif ($method === 'DELETE') {
    if ($convId === '') {
        http_response_code(400);
        echo json_encode(['error' => 'Missing conversation id.']);
        exit;
    }
    $targetUrl .= '/' . rawurlencode($convId) . '?user_id=' . $userId;
} else {
    http_response_code(405);
    echo json_encode(['error' => 'Method Not Allowed.']);
    exit;
}

$headers = [
    'Accept: application/json',
];
if ($body !== null) {
    $headers[] = 'Content-Type: application/json';
}
if ($apiKey !== null && $apiKey !== '') {
    $headers[] = 'Authorization: Bearer ' . $apiKey;
}

$ch = curl_init($targetUrl);
if ($ch === false) {
    http_response_code(500);
    echo json_encode(['error' => 'Failed to initialize HTTP client.']);
    exit;
}

$opts = [
    CURLOPT_CUSTOMREQUEST  => $method,
    CURLOPT_HTTPHEADER     => $headers,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_CONNECTTIMEOUT => 10,
    CURLOPT_TIMEOUT        => 30,
    CURLOPT_FOLLOWLOCATION => false,
];
if ($body !== null) {
    $opts[CURLOPT_POSTFIELDS] = $body;
}
curl_setopt_array($ch, $opts);

$responseBody = curl_exec($ch);
$curlError    = curl_error($ch);
$httpCode     = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
curl_close($ch);

if ($responseBody === false) {
    http_response_code(502);
    echo json_encode(['error' => 'Unable to reach AI backend: ' . $curlError]);
    exit;
}

http_response_code($httpCode > 0 ? $httpCode : 200);
echo $responseBody;
