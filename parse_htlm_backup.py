from bs4 import BeautifulSoup
import json
from datetime import datetime
import re

class TelegramParser:
    def __init__(self, html_file):
        self.html_file = html_file
        self.soup = None
        
    def load_and_parse(self):
        try:
            with open(self.html_file, 'r', encoding='utf-8') as f:
                self.soup = BeautifulSoup(f.read(), 'lxml')
            return True
        except Exception as e:
            print(f"Error loading file: {e}")
            return False
    
    def analyze_structure(self):
        """Quick analysis to understand the HTML structure including polls"""
        if not self.soup:
            print("Please load the file first")
            return
        
        print("=== HTML STRUCTURE ANALYSIS ===")
        
        # Find all classes used
        all_classes = set()
        for element in self.soup.find_all(class_=True):
            all_classes.update(element.get('class', []))
        
        print("Found classes:", sorted(all_classes))
        
        # Check for poll-related classes
        poll_classes = [cls for cls in all_classes if 'poll' in cls.lower()]
        if poll_classes:
            print(f"Poll-related classes found: {poll_classes}")
        
        # Count message-like elements
        message_candidates = []
        for cls in all_classes:
            if 'message' in cls or 'msg' in cls or 'chat' in cls:
                elements = self.soup.find_all(class_=cls)
                message_candidates.append((cls, len(elements)))
        
        print("Message candidates:", message_candidates)
        
        # Analyze poll structure
        print("\n=== POLL STRUCTURE ANALYSIS ===")
        poll_elements = self.soup.select('[class*="poll"], [class*="Poll"]')
        print(f"Found {len(poll_elements)} potential poll elements")
        
        for i, poll in enumerate(poll_elements[:3]):  # Show first 3 polls
            print(f"Poll element {i+1}:")
            print(f"  Classes: {poll.get('class')}")
            print(f"  HTML snippet: {str(poll)[:200]}...")
            print("---")
    
    def parse_messages(self):
        if not self.soup:
            return []
        
        messages = []
        
        # Try different possible message container selectors
        possible_selectors = [
            '.message',
            '.msg',
            '.message_default',
            '.history',
            '[class*="message"]',
            '[class*="msg"]'
        ]
        
        for selector in possible_selectors:
            message_elements = self.soup.select(selector)
            if message_elements:
                print(f"Found {len(message_elements)} messages using selector: {selector}")
                break
        else:
            print("No messages found with common selectors")
            return []
        
        for i, msg_element in enumerate(message_elements):
            try:
                message_data = self.parse_single_message(msg_element)
                messages.append(message_data)
            except Exception as e:
                print(f"Error parsing message {i}: {e}")
                continue
        
        return messages
    
    def parse_single_message(self, element):
        # Check if this message contains a poll
        poll_data = self._extract_poll_info(element)
        
        message_data = {
            'id': element.get('id', ''),
            'sender': self._extract_text(element, ['.from_name', '.sender', '.user']),
            'date': self._extract_text(element, ['.date', '.time', '.message_date']),
            'text': self._extract_text(element, ['.text', '.message_text', '.content']),
            'media': self._extract_media(element),
            'links': self._extract_links(element),
            'reply_to': self._extract_reply_info(element),
            'forwarded': self._extract_forwarded_info(element),
            'poll': poll_data  # NEW: Add poll information
        }
        
        return message_data
    
    def _extract_text(self, element, selectors):
        for selector in selectors:
            found = element.select_one(selector)
            if found:
                return found.get_text().strip()
        return ""
    
    def _extract_media(self, element):
        media = []

        # Find all elements with href or src attributes
        media_elements = element.find_all(['a', 'img', 'video', 'audio'], 
                                        href=True) + element.find_all(['img', 'video', 'audio'], 
                                                                      src=True)

        for elem in media_elements:
            url = elem.get('href') or elem.get('src')
            if not url:
                continue

            # Parse the URL to get the path
            media_type = None
            name = elem.get_text().strip() or elem.get('title', '') or elem.get('alt', '')

            # Extract the directory path from URL
            if '/' in url:
                # Get the first directory name
                path_parts = url.split('/')
                for i, part in enumerate(path_parts):
                    if part in ['photos', 'files', 'voice_messages', 'video_files', 
                                'round_video_messages', 'stickers', 'images']:
                        folder = part
                        break
                else:
                    folder = None
            else:
                folder = None

            # Map folder to media type
            folder_to_type = {
                'photos': 'photo',
                'files': 'document',
                'voice_messages': 'voice message',
                'video_files': 'video',
                'round_video_messages': 'video note',
                'stickers': 'sticker',
                'images': 'photo'  # will be overridden for GIFs below
            }

            if folder in folder_to_type:
                media_type = folder_to_type[folder]
                # Special handling for images folder - check if it's a GIF
                if folder == 'images' and url.lower().endswith('.gif'):
                    media_type = 'animation'
            else:
                # Fallback to file extension detection
                if url.lower().endswith(('.mp3', '.wav', '.ogg', '.m4a')):
                    media_type = 'audio'
                elif url.lower().endswith('.gif'):
                    media_type = 'animation'
                elif url.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.webp')):
                    media_type = 'photo'
                elif url.lower().endswith(('.mp4', '.avi', '.mov', '.webm', '.mkv')):
                    media_type = 'video'
                elif url.lower().endswith(('.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.zip', '.rar')):
                    media_type = 'document'

            if media_type:
                media.append({
                    'type': media_type,
                    'name': name,
                    'url': url
                })

        return media
    
    def _extract_links(self, element):
        links = []
        for a in element.find_all('a', href=True):
            if a['href'].startswith(('http', '#', '/')):
                links.append({
                    'text': a.get_text().strip(),
                    'url': a['href']
                })
        return links
    
    def _extract_reply_info(self, element):
        reply_selectors = ['.reply', '.reply_to', '.replied', '[class*="reply"]']
        
        for selector in reply_selectors:
            reply_elem = element.select_one(selector)
            if reply_elem:
                reply_link = reply_elem.find('a', href=True)
                
                reply_info = {
                    'text': reply_elem.get_text().strip(),
                    'has_link': False,
                    'link_target': None,
                    'link_text': None
                }
                
                if reply_link:
                    reply_info.update({
                        'has_link': True,
                        'link_target': reply_link.get('href', ''),
                        'link_text': reply_link.get_text().strip()
                    })
                
                return reply_info
        
        return None
    
    def _extract_forwarded_info(self, element):
        forwarded_selectors = ['.forwarded', '.forward', '[class*="forward"]']
        
        for selector in forwarded_selectors:
            forwarded_elem = element.select_one(selector)
            if forwarded_elem:
                forwarded_info = {
                    'text': forwarded_elem.get_text().strip(),
                    'from_user': None,
                    'has_link': False,
                    'link_target': None
                }
                
                text = forwarded_elem.get_text().strip()
                if 'from' in text.lower():
                    match = re.search(r'(?:from|от)\s+(.+)', text, re.IGNORECASE)
                    if match:
                        forwarded_info['from_user'] = match.group(1).strip()
                
                link = forwarded_elem.find('a', href=True)
                if link:
                    forwarded_info.update({
                        'has_link': True,
                        'link_target': link.get('href', '')
                    })
                
                return forwarded_info
        
        return None
    
    def _extract_poll_info(self, element):
        """Extract poll information from message element"""
        poll_selectors = [
            '.poll', '.poll_message', '.poll_wrap', 
            '[class*="poll"]', '[class*="Poll"]'
        ]
        
        for selector in poll_selectors:
            poll_elem = element.select_one(selector)
            if poll_elem:
                return self._parse_poll_structure(poll_elem)
        
        return None
    
    def _parse_poll_structure(self, poll_element):
        """Parse the detailed structure of a poll"""
        poll_data = {
            'type': 'poll',
            'question': None,
            'options': [],
            'total_voters': None,
            'is_quiz': False,
            'correct_option': None
        }
        
        # Extract poll question
        question_selectors = ['.poll_question', '.poll_title', '.question', '[class*="question"]']
        for selector in question_selectors:
            question_elem = poll_element.select_one(selector)
            if question_elem:
                poll_data['question'] = question_elem.get_text().strip()
                break
        
        # Extract poll options
        option_selectors = [
            '.poll_option', '.option', '.answer', 
            '.poll_answer', '[class*="option"]', '[class*="answer"]'
        ]
        
        for selector in option_selectors:
            option_elems = poll_element.select(selector)
            if option_elems:
                for option_elem in option_elems:
                    option_text = option_elem.get_text().strip()
                    
                    # Try to extract percentage and voter count
                    percentage = None
                    voters = None
                    
                    # Look for percentage patterns like "75%", "75 %", "(75%)"
                    percentage_match = re.search(r'(\d+)%', option_text)
                    if percentage_match:
                        percentage = int(percentage_match.group(1))
                    
                    # Look for voter count patterns
                    voters_match = re.search(r'(\d+)\s*(?:голос|vote|voter)', option_text, re.IGNORECASE)
                    if voters_match:
                        voters = int(voters_match.group(1))
                    
                    # Clean the option text by removing metrics
                    clean_text = re.sub(r'\(\d+%\)|\d+%|\d+\s*(?:голос|vote)', '', option_text).strip()
                    
                    option_data = {
                        'text': clean_text,
                        'percentage': percentage,
                        'voters': voters,
                        'is_correct': False
                    }
                    
                    # Check if this is the correct answer (for quizzes)
                    if 'correct' in option_elem.get('class', []) or 'right' in option_elem.get('class', []):
                        option_data['is_correct'] = True
                        poll_data['is_quiz'] = True
                    
                    poll_data['options'].append(option_data)
                break
        
        # Extract total voters
        total_selectors = ['.poll_total', '.total_voters', '.voters_total', '[class*="total"]']
        for selector in total_selectors:
            total_elem = poll_element.select_one(selector)
            if total_elem:
                total_text = total_elem.get_text().strip()
                # Extract number from text like "Total voters: 123" or "123 voters"
                numbers = re.findall(r'\d+', total_text)
                if numbers:
                    poll_data['total_voters'] = int(numbers[0])
                break
        
        # If no options were found with specific selectors, try a broader approach
        if not poll_data['options']:
            self._fallback_poll_parsing(poll_element, poll_data)
        
        return poll_data
    
    def _fallback_poll_parsing(self, poll_element, poll_data):
        """Fallback method for parsing polls with unusual structure"""
        # Look for list items or divs that might be options
        potential_options = poll_element.select('li, div, p')
        
        for option in potential_options:
            option_text = option.get_text().strip()
            if option_text and len(option_text) > 2:  # Basic filter
                # Skip if it looks like metadata (numbers, percentages, etc.)
                if not re.search(r'^\d+%$|^\d+\s*votes?$|total|всего', option_text, re.IGNORECASE):
                    poll_data['options'].append({
                        'text': option_text,
                        'percentage': None,
                        'voters': None,
                        'is_correct': False
                    })

# Additional utility function to analyze polls specifically
def analyze_polls_in_detail(html_file):
    """Detailed analysis of poll structure"""
    with open(html_file, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f.read(), 'lxml')
    
    print("=== DETAILED POLL ANALYSIS ===")
    
    # Find all elements that might be polls
    poll_candidates = soup.select('[class*="poll"], [class*="Poll"]')
    print(f"Found {len(poll_candidates)} poll candidate elements")
    
    for i, poll in enumerate(poll_candidates):
        print(f"\nPoll {i+1}:")
        print(f"Classes: {poll.get('class')}")
        print("HTML structure:")
        
        # Show the hierarchy
        for child in poll.children:
            if child.name:  # Only named elements
                print(f"  {child.name}: classes={child.get('class')}, text='{child.get_text()[:50]}...'")
        
        print("---")

# Usage example
if __name__ == "__main__":
    parser = TelegramParser('./ChatExport_2025-09-17/messages.html')
    if parser.load_and_parse():
        # First, analyze the structure to understand poll format
        parser.analyze_structure()
        
        # Optional: detailed poll analysis
        # analyze_polls_in_detail('telegram_backup.html')
        
        messages = parser.parse_messages()
        
        # Find messages with polls
        poll_messages = [msg for msg in messages if msg['poll']]
        print(f"\nFound {len(poll_messages)} messages containing polls")
        
        # Show poll examples
        for i, msg in enumerate(poll_messages[:3]):
            print(f"\nPoll example {i+1}:")
            print(f"From: {msg['sender']}")
            print(f"Question: {msg['poll']['question']}")
            print("Options:")
            for opt in msg['poll']['options']:
                checkmark = " ✓" if opt.get('is_correct') else ""
                percent = f" ({opt['percentage']}%)" if opt['percentage'] else ""
                print(f"  - {opt['text']}{percent}{checkmark}")
            if msg['poll']['total_voters']:
                print(f"Total voters: {msg['poll']['total_voters']}")
        
        # Save to JSON
        with open('parsed_messages.json', 'w', encoding='utf-8') as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
        
        print(f"\nParsed {len(messages)} messages total")
