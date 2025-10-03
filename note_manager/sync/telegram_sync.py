import json
import logging
from datetime import datetime, timezone
from typing import List, Any, Optional
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

from .base import SyncProvider, SyncResult, CleanupResult, RawMessage


class TelegramSyncProvider(SyncProvider):
    """Telegram bot integration"""

    def __init__(self, bot_token: str, allowed_user_id: int):
        self.bot_token = bot_token
        self.allowed_user_id = allowed_user_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.app_config_manager = None  # Will be set by sync manager
        self.sync_state_manager = None  # Will be set by sync manager
        self._setup_logging()

    def _setup_logging(self) -> None:
        """Setup logging to app folder"""
        from ..config.path_manager import PathManager
        path_manager = PathManager()
        self.log_dir = path_manager.get_app_dir()

        # Clean up old logs first
        self._cleanup_old_logs()

        # Use date-based log filename
        log_file = self.log_dir / f'telegram_sync_{datetime.now().strftime("%Y-%m-%d")}.log'

        # Create logger
        self.logger = logging.getLogger('telegram_sync')
        self.logger.setLevel(logging.DEBUG)

        # Remove existing handlers to avoid duplicates
        self.logger.handlers.clear()

        # Create file handler
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.DEBUG)

        # Create formatter
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        fh.setFormatter(formatter)

        # Add handler to logger
        self.logger.addHandler(fh)

    def _cleanup_old_logs(self) -> None:
        """Remove log files older than 1 day"""
        import glob
        import os
        from datetime import timedelta

        # Find all telegram sync log files
        log_pattern = str(self.log_dir / 'telegram_sync_*.log')
        log_files = glob.glob(log_pattern)

        cutoff_time = datetime.now() - timedelta(days=1)

        for log_file in log_files:
            try:
                # Get file modification time
                file_mtime = datetime.fromtimestamp(os.path.getmtime(log_file))

                # Remove if older than 1 day
                if file_mtime < cutoff_time:
                    os.remove(log_file)
            except Exception:
                # Ignore errors during cleanup
                pass

    def sync_incoming(self) -> SyncResult:
        """Pull new notes from Telegram"""
        self.logger.info("=== Starting Telegram sync ===")
        try:
            updates = self._get_updates()
            self.logger.info(f"Fetched {len(updates)} updates from Telegram")

            new_messages = []
            processed_message_ids = []
            old_message_ids = []
            unauthorized_attempts = []
            highest_update_id = None

            for update in updates:
                update_id = update.get('update_id')
                if update_id is not None:
                    highest_update_id = max(highest_update_id or 0, update_id)
                message = update.get('message', {})
                message_id = message.get('message_id')
                user_id = message.get('from', {}).get('id')
                text = message.get('text', '').strip()
                message_date = message.get('date')

                self.logger.debug(f"Processing update {update_id}: msg_id={message_id}, user={user_id}, text={repr(text[:50])}")

                if not all([message_id, user_id, text, message_date]):
                    self.logger.debug("Skipping incomplete message")
                    continue

                # Ignore /start command - it's Telegram's initial message
                if text.strip() == "/start":
                    self.logger.debug("Skipping /start command")
                    continue

                if user_id != self.allowed_user_id:
                    unauthorized_attempts.append({
                        'user_id': user_id,
                        'username': message.get('from', {}).get('username', 'unknown'),
                        'text': text,
                        'timestamp': datetime.fromtimestamp(message_date, tz=timezone.utc).isoformat()
                    })
                    
                    # Print warning immediately
                    print(f"🔒 UNAUTHORIZED ACCESS ATTEMPT from user ID: {user_id}")
                    
                    delete_success, delete_reason = self._delete_message(message_id)
                    if not delete_success and delete_reason == "message_not_deletable":
                        # Only track as old message if it's genuinely too old to delete
                        old_message_ids.append(message_id)
                    continue
                
                # Convert from UTC timestamp to local timezone
                message_dt = datetime.fromtimestamp(message_date)

                self.logger.info(f"Creating raw message from message {message_id}: content={repr(text)}, timestamp={message_dt.isoformat()}")

                raw_message = RawMessage(
                    content=text,
                    timestamp=message_dt.isoformat(),
                    source_type="telegram"
                )

                new_messages.append(raw_message)
                processed_message_ids.append(message_id)

                delete_success, delete_reason = self._delete_message(message_id)
                self.logger.info(f"Delete message {message_id}: success={delete_success}, reason={delete_reason}")
                if not delete_success and delete_reason == "message_not_deletable":
                    # Only track as old message if it's genuinely too old to delete
                    old_message_ids.append(message_id)
            
            # Update offset in sync state to acknowledge processed updates
            if highest_update_id is not None and self.sync_state_manager:
                sync_state = self.sync_state_manager.load_sync_state()
                if 'telegram' not in sync_state:
                    sync_state['telegram'] = {}
                sync_state['telegram']['last_update_offset'] = highest_update_id + 1
                self.sync_state_manager.save_sync_state(sync_state)

            self.logger.info(f"Sync complete: {len(new_messages)} new messages, {len(processed_message_ids)} processed, {len(old_message_ids)} old, {len(unauthorized_attempts)} unauthorized")

            return SyncResult(
                new_messages=new_messages,
                processed_message_ids=processed_message_ids,
                old_message_ids=old_message_ids,
                unauthorized_attempts=unauthorized_attempts,
                error=None
            )
            
        except Exception as e:
            self.logger.error(f"Telegram sync failed: {e}", exc_info=True)
            return SyncResult([], [], [], [], str(e))
    
    def cleanup_processed_messages(self, message_ids: List[Any]) -> CleanupResult:
        """Try to clean up old messages"""
        cleaned_count = 0
        remaining_old_ids = []
        
        for message_id in message_ids:
            delete_success, delete_reason = self._delete_message(message_id)
            if delete_success:
                cleaned_count += 1
            elif delete_reason == "message_not_deletable":
                # Only keep tracking messages that are genuinely undeletable
                remaining_old_ids.append(message_id)
            # Don't track messages that failed for other reasons (API errors, etc.)
        
        return CleanupResult(cleaned_count, remaining_old_ids)
    
    def is_configured(self) -> bool:
        """Check if provider is properly configured"""
        return bool(self.bot_token and self.allowed_user_id)
    
    def test_connection(self) -> bool:
        """Test connection to Telegram API"""
        try:
            response = self._make_request('getMe')
            return response.get('ok', False)
        except:
            return False
    
    def _get_updates(self) -> List[dict]:
        """Get updates from Telegram with offset tracking"""
        try:
            params = {'limit': 100}
            
            # Get last processed offset from sync state
            if self.sync_state_manager:
                sync_state = self.sync_state_manager.load_sync_state()
                telegram_state = sync_state.get('telegram', {})
                last_offset = telegram_state.get('last_update_offset')
                
                if last_offset is not None:
                    params['offset'] = last_offset
            
            response = self._make_request('getUpdates', params)
            if response.get('ok'):
                return response.get('result', [])
            return []
        except:
            return []
    
    def _delete_message(self, message_id: int) -> tuple[bool, str]:
        """Delete a message from Telegram chat"""
        try:
            response = self._make_request('deleteMessage', {
                'chat_id': self.allowed_user_id,
                'message_id': message_id
            })
            
            if response.get('ok', False):
                return True, "success"
            else:
                # Get error description from response
                error_code = response.get('error_code', 0)
                error_description = response.get('description', 'unknown error')
                
                # Check if it's a "message too old" or "message not found" error
                if error_code == 400 and ('too old' in error_description.lower() or 
                                         'message to delete not found' in error_description.lower() or
                                         'message can\'t be deleted' in error_description.lower()):
                    return False, "message_not_deletable"
                else:
                    return False, f"api_error: {error_description}"
                    
        except Exception as e:
            return False, f"request_failed: {str(e)}"
    
    def _make_request(self, method: str, params: Optional[dict] = None) -> dict:
        """Make HTTP request to Telegram API"""
        url = f"{self.base_url}/{method}"
        
        if params:
            data = urllib.parse.urlencode(params).encode('utf-8')
            req = urllib.request.Request(url, data=data, method='POST')
            req.add_header('Content-Type', 'application/x-www-form-urlencoded')
        else:
            req = urllib.request.Request(url)
        
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode('utf-8'))