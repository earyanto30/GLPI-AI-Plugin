<?php

declare(strict_types=1);

if (!defined('GLPI_ROOT')) {
    include('../../../inc/includes.php');
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Content-Type: application/json; charset=UTF-8');
    http_response_code(405);
    echo json_encode(['error' => 'Method Not Allowed. Use POST.']);
    exit;
}

if (!Session::getLoginUserID()) {
    header('Content-Type: application/json; charset=UTF-8');
    http_response_code(401);
    echo json_encode(['error' => 'Authentication required.']);
    exit;
}

Session::checkLoginUser();

if (!class_exists('Glpi\\Http\\CsrfChecker')) {
    $csrfToken = $_SERVER['HTTP_X_GLPI_CSRF_TOKEN'] ?? ($_POST['_glpi_csrf_token'] ?? '');
    if (!is_string($csrfToken) || $csrfToken === '' || !Session::validateCSRF(['_glpi_csrf_token' => $csrfToken], true)) {
        header('Content-Type: application/json; charset=UTF-8');
        http_response_code(403);
        echo json_encode(['error' => 'Invalid or missing CSRF token.']);
        exit;
    }
}

$rawBody = file_get_contents('php://input');
$payload = is_string($rawBody) && $rawBody !== '' ? json_decode($rawBody, true) : null;

if (!is_array($payload)) {
    header('Content-Type: application/json; charset=UTF-8');
    http_response_code(400);
    echo json_encode(['error' => 'Invalid JSON request body.']);
    exit;
}

$message = trim((string) ($payload['message'] ?? ''));
if ($message === '') {
    header('Content-Type: application/json; charset=UTF-8');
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

$config     = PluginGlpiaiConfig::getConfig();
$backendUrl = trim($config['backend_url']);
$apiKey     = $config['api_key'];

if ($backendUrl === '' || !filter_var($backendUrl, FILTER_VALIDATE_URL)) {
    header('Content-Type: application/json; charset=UTF-8');
    http_response_code(500);
    echo json_encode(['error' => 'AI backend URL is not configured.']);
    exit;
}

$streamUrl = preg_replace('#/api/glpi-chat/?$#', '/api/glpi-chat/stream', $backendUrl);
if (!is_string($streamUrl) || $streamUrl === $backendUrl) {
    $streamUrl = rtrim($backendUrl, '/') . '/stream';
}

$enableWebSearch = ((int) ($config['enable_web_search'] ?? 0) === 1) && !empty($payload['enable_web_search']);

$forwardBody = json_encode([
    'message'           => $message,
    'conversation_id'   => $conversationId,
    'attachments'       => $attachments,
    'history'           => [],
    'user_id'           => (int) Session::getLoginUserID(),
    'username'          => (string) ($_SESSION['glpiname'] ?? ''),
    'profile'           => (string) ($_SESSION['glpiactiveprofile']['name'] ?? ''),
    'enable_db_write'   => (bool) $config['enable_db_write'],
    'enable_web_search' => $enableWebSearch,
    'is_retry'          => !empty($payload['is_retry']),
    'edit_message_id'   => (isset($payload['edit_message_id']) && is_numeric($payload['edit_message_id'])) ? (int) $payload['edit_message_id'] : null,
], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);

// Release PHP session lock before long-lived SSE stream
if (session_status() === PHP_SESSION_ACTIVE) {
    session_write_close();
}

@ini_set('zlib.output_compression', '0');
@ini_set('implicit_flush', '1');
while (ob_get_level() > 0) {
    @ob_end_flush();
}
ob_implicit_flush(true);

header('Content-Type: text/event-stream; charset=UTF-8');
header('Cache-Control: no-cache, no-store, must-revalidate');
header('X-Accel-Buffering: no');

$headers = [
    'Content-Type: application/json',
    'Accept: text/event-stream',
];
if ($apiKey !== null && $apiKey !== '') {
    $headers[] = 'Authorization: Bearer ' . $apiKey;
}

$ch = curl_init($streamUrl);
if ($ch === false) {
    echo 'data: ' . json_encode(['type' => 'error', 'error' => 'Failed to initialize HTTP client.']) . "\n\n";
    @flush();
    exit;
}

curl_setopt_array($ch, [
    CURLOPT_POST           => true,
    CURLOPT_POSTFIELDS     => $forwardBody,
    CURLOPT_HTTPHEADER     => $headers,
    CURLOPT_RETURNTRANSFER => false,
    CURLOPT_CONNECTTIMEOUT => 10,
    CURLOPT_TIMEOUT        => 120,
    CURLOPT_FOLLOWLOCATION => false,
    CURLOPT_WRITEFUNCTION  => static function ($ch, string $chunk): int {
        echo $chunk;
        @flush();
        return strlen($chunk);
    },
]);

$ok        = curl_exec($ch);
$curlError = curl_error($ch);
curl_close($ch);

if ($ok === false) {
    echo 'data: ' . json_encode(['type' => 'error', 'error' => 'Unable to reach AI backend: ' . $curlError]) . "\n\n";
    @flush();
}
