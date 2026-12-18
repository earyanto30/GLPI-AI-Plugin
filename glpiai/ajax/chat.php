<?php

declare(strict_types=1);

if (!defined('GLPI_ROOT')) {
    include('../../../inc/includes.php');
}

header('Content-Type: application/json; charset=UTF-8');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['error' => 'Method Not Allowed. Use POST.']);
    exit;
}

if (!Session::getLoginUserID()) {
    http_response_code(401);
    echo json_encode(['error' => 'Authentication required.']);
    exit;
}

Session::checkLoginUser();

// Explicit CSRF token validation for GLPI 10.x / 11.x.
// On GLPI 12+, Glpi\Http\CsrfChecker enforces Sec-Fetch-Site/Origin at the kernel level.
if (!class_exists('Glpi\\Http\\CsrfChecker')) {
    $csrfToken = $_SERVER['HTTP_X_GLPI_CSRF_TOKEN'] ?? ($_POST['_glpi_csrf_token'] ?? '');
    if (!is_string($csrfToken) || $csrfToken === '' || !Session::validateCSRF(['_glpi_csrf_token' => $csrfToken], true)) {
        http_response_code(403);
        echo json_encode(['error' => 'Invalid or missing CSRF token.']);
        exit;
    }
}

$rawBody = file_get_contents('php://input');
$payload = is_string($rawBody) && $rawBody !== '' ? json_decode($rawBody, true) : null;

if (!is_array($payload)) {
    http_response_code(400);
    echo json_encode(['error' => 'Invalid JSON request body.']);
    exit;
}

$message = trim((string) ($payload['message'] ?? ''));
if ($message === '') {
    http_response_code(400);
    echo json_encode(['error' => 'Message cannot be empty.']);
    exit;
}

$conversationId = null;
if (isset($payload['conversation_id']) && is_string($payload['conversation_id'])) {
    $trimmedConv = trim($payload['conversation_id']);
    if ($trimmedConv !== '') {
        $conversationId = $trimmedConv;
    }
}

$attachments = [];
if (isset($payload['attachments']) && is_array($payload['attachments'])) {
    foreach (array_slice($payload['attachments'], 0, 5) as $att) {
        if (!is_array($att)) {
            continue;
        }
        $docId = (int) ($att['document_id'] ?? 0);
        if ($docId > 0) {
            $attachments[] = [
                'document_id' => $docId,
                'filename'    => (string) ($att['filename'] ?? ('document_' . $docId)),
                'mime'        => (string) ($att['mime'] ?? 'image/png'),
                'preview_url' => (string) ($att['preview_url'] ?? ''),
            ];
        }
    }
}

$history = [];
if (isset($payload['history']) && is_array($payload['history'])) {
    foreach (array_slice($payload['history'], -20) as $entry) {
        if (!is_array($entry)) {
            continue;
        }
        $role    = (string) ($entry['role'] ?? '');
        $content = trim((string) ($entry['content'] ?? ''));
        if (in_array($role, ['user', 'assistant'], true) && $content !== '') {
            $history[] = [
                'role'    => $role,
                'content' => $content,
            ];
        }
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

$enableWebSearch = ((int) ($config['enable_web_search'] ?? 0) === 1) && !empty($payload['enable_web_search']);

$forwardBody = json_encode([
    'message'           => $message,
    'conversation_id'   => $conversationId,
    'attachments'       => $attachments,
    'history'           => $history,
    'user_id'           => (int) Session::getLoginUserID(),
    'username'          => (string) ($_SESSION['glpiname'] ?? ''),
    'profile'           => (string) ($_SESSION['glpiactiveprofile']['name'] ?? ''),
    'enable_db_write'   => (bool) $config['enable_db_write'],
    'enable_web_search' => $enableWebSearch,
], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);

if ($forwardBody === false) {
    http_response_code(500);
    echo json_encode(['error' => 'Failed to encode request payload.']);
    exit;
}

$headers = [
    'Content-Type: application/json',
    'Accept: application/json',
];

if ($apiKey !== null && $apiKey !== '') {
    $headers[] = 'Authorization: Bearer ' . $apiKey;
}

$ch = curl_init($backendUrl);
if ($ch === false) {
    http_response_code(500);
    echo json_encode(['error' => 'Failed to initialize HTTP client.']);
    exit;
}

curl_setopt_array($ch, [
    CURLOPT_POST           => true,
    CURLOPT_POSTFIELDS     => $forwardBody,
    CURLOPT_HTTPHEADER     => $headers,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_CONNECTTIMEOUT => 10,
    CURLOPT_TIMEOUT        => 120,
    CURLOPT_FOLLOWLOCATION => false,
]);

$responseBody = curl_exec($ch);
$curlError    = curl_error($ch);
$httpCode     = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
curl_close($ch);

if ($responseBody === false) {
    http_response_code(502);
    echo json_encode([
        'error' => 'Unable to reach AI backend: ' . $curlError,
    ]);
    exit;
}

$decoded = json_decode((string) $responseBody, true);

if ($httpCode >= 400) {
    http_response_code($httpCode);
    if (is_array($decoded)) {
        echo json_encode($decoded, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    } else {
        echo json_encode(['error' => 'AI backend returned HTTP ' . $httpCode]);
    }
    exit;
}

if (is_array($decoded)) {
    echo json_encode($decoded, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

echo json_encode([
    'reply' => (string) $responseBody,
], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
