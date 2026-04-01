import math
import random
import sys
from dataclasses import dataclass

import pygame


WIDTH, HEIGHT = 1280, 720
FPS = 60

MENU = "menu"
PLAYING = "playing"


def clamp(value, low, high):
    return max(low, min(high, value))


def lerp(a, b, t):
    return a + (b - a) * t


def draw_rounded_panel(surface, rect, color, radius=24, shadow=True, border=None, shadow_alpha=70):
    if shadow:
        shadow_surface = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_surface,
            (0, 0, 0, shadow_alpha),
            pygame.Rect(8, 8, rect.width, rect.height),
            border_radius=radius + 4,
        )
        surface.blit(shadow_surface, (rect.x - 8, rect.y - 4))

    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surface, border, rect, width=2, border_radius=radius)


def draw_gradient_background(surface, top_color, bottom_color):
    for y in range(HEIGHT):
        blend = y / HEIGHT
        color = (
            int(lerp(top_color[0], bottom_color[0], blend)),
            int(lerp(top_color[1], bottom_color[1], blend)),
            int(lerp(top_color[2], bottom_color[2], blend)),
        )
        pygame.draw.line(surface, color, (0, y), (WIDTH, y))


def draw_glow_circle(surface, center, radius, color, alpha):
    glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for ring in range(radius, 0, -8):
        ring_alpha = int(alpha * (ring / radius) ** 2)
        pygame.draw.circle(glow, (*color, ring_alpha), (radius, radius), ring)
    surface.blit(glow, (center[0] - radius, center[1] - radius), special_flags=pygame.BLEND_RGBA_ADD)


@dataclass
class Email:
    subject: str
    sender: str
    sender_address: str
    message: str
    link_preview: str
    verdict: str
    clue: str
    lesson: str

    @property
    def is_phishing(self):
        return self.verdict == "phishing"


class Button:
    def __init__(self, rect, text, base_color, hover_color, text_color, accent):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.base_color = base_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.accent = accent
        self.hovered = False

    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hovered

    def draw(self, surface, fonts):
        offset = -4 if self.hovered else 0
        scale = 1.03 if self.hovered else 1.0
        draw_rect = self.rect.inflate(int(self.rect.width * (scale - 1.0)), int(self.rect.height * (scale - 1.0)))
        draw_rect.y += offset

        draw_rounded_panel(
            surface,
            draw_rect,
            self.hover_color if self.hovered else self.base_color,
            radius=20,
            shadow=True,
            border=self.accent,
            shadow_alpha=95,
        )

        accent_rect = pygame.Rect(draw_rect.x, draw_rect.bottom - 8, draw_rect.width, 8)
        pygame.draw.rect(surface, self.accent, accent_rect, border_bottom_left_radius=20, border_bottom_right_radius=20)

        label = fonts["button"].render(self.text, True, self.text_color)
        surface.blit(label, label.get_rect(center=draw_rect.center))


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("PhishGuard Academy")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        self.fonts = {
            "hero": pygame.font.SysFont("segoeui", 52, bold=True),
            "title": pygame.font.SysFont("segoeui", 36, bold=True),
            "subtitle": pygame.font.SysFont("segoeui", 22),
            "body": pygame.font.SysFont("segoeui", 24),
            "small": pygame.font.SysFont("segoeui", 18),
            "button": pygame.font.SysFont("segoeui", 24, bold=True),
            "metric": pygame.font.SysFont("consolas", 28, bold=True),
        }

        self.palette = {
            "bg_top": (7, 16, 30),
            "bg_bottom": (2, 8, 18),
            "panel": (13, 24, 38),
            "panel_alt": (18, 31, 49),
            "panel_soft": (26, 42, 63),
            "line": (44, 69, 100),
            "text": (230, 241, 255),
            "muted": (139, 167, 195),
            "cyan": (0, 209, 255),
            "green": (39, 211, 134),
            "red": (255, 93, 111),
            "amber": (255, 188, 77),
        }

        self.all_emails = self.build_email_pool()
        self.state = MENU
        self.score = 0
        self.level = 1
        self.streak = 0
        self.timer_limit = 14.0
        self.time_left = self.timer_limit
        self.email_index = 0
        self.current_email = None
        self.deck = []
        self.feedback = ""
        self.feedback_color = self.palette["text"]
        self.feedback_timer = 0.0
        self.transition = 1.0
        self.pulse_time = 0.0
        self.review_active = False
        self.review_title = ""
        self.review_lines = []
        self.review_color = self.palette["cyan"]

        self.start_button = Button(
            (480, 530, 320, 72),
            "START ANALYSIS",
            (17, 41, 64),
            (24, 58, 89),
            self.palette["text"],
            self.palette["cyan"],
        )
        self.restart_button = Button(
            (500, 500, 280, 68),
            "RESTART",
            (17, 41, 64),
            (24, 58, 89),
            self.palette["text"],
            self.palette["cyan"],
        )
        self.phishing_button = Button(
            (760, 610, 210, 64),
            "PHISHING [P]",
            (68, 22, 33),
            (105, 34, 50),
            self.palette["text"],
            self.palette["red"],
        )
        self.safe_button = Button(
            (990, 610, 170, 64),
            "SAFE [S]",
            (17, 61, 45),
            (23, 85, 63),
            self.palette["text"],
            self.palette["green"],
        )
        self.continue_button = Button(
            (945, 556, 180, 56),
            "CONTINUE",
            (17, 41, 64),
            (24, 58, 89),
            self.palette["text"],
            self.palette["cyan"],
        )

        self.start_new_game()

    def build_email_pool(self):
        return [
            Email(
                "Urgent: Verify Your Payroll Details",
                "HR Support",
                "payroll@company-portal.co",
                "We detected an issue with your salary account. Verify your details within 30 minutes to avoid delayed payment.",
                "https://company-payrolI.com/verify",
                "phishing",
                "Urgent pressure and the domain uses a capital I instead of an l.",
                "Phishing messages often create panic and hide lookalike domains inside links.",
            ),
            Email(
                "Quarterly Security Awareness Workshop",
                "IT Training",
                "training@school.edu",
                "Reminder: the cybersecurity awareness workshop starts Friday at 2 PM in Lab 4. Attendance link is on the student portal.",
                "portal.school.edu/training",
                "safe",
                "Internal sender, routine language, and a legitimate school domain.",
                "Safe emails usually match a real context, avoid pressure tactics, and point to trusted domains.",
            ),
            Email(
                "Bank Notice: Suspicious Login Attempt",
                "SecureBank",
                "alerts@securebnk.com",
                "A login attempt from a new device was blocked. Open the attached form and confirm your account now.",
                "Attachment: account_review.zip",
                "phishing",
                "Misspelled bank domain and a risky compressed attachment.",
                "Compressed or executable attachments are common phishing delivery methods, especially in fake bank alerts.",
            ),
            Email(
                "Library Book Due Tomorrow",
                "Campus Library",
                "notices@library.school.edu",
                "Your borrowed book is due tomorrow. Renew online if you need more time.",
                "https://library.school.edu/account",
                "safe",
                "Matches a normal service reminder and uses the official domain.",
                "Routine reminders from known school services are safer when the sender and link both match the institution.",
            ),
            Email(
                "DocuSign: Shared File Requires Login",
                "DocuSign",
                "documents@docusign-secure.net",
                "A document has been shared with you. Sign in immediately to avoid automatic cancellation.",
                "https://docusign-login-secure.net/view",
                "phishing",
                "Third-party lookalike domain and unnecessary urgency.",
                "Attackers frequently imitate document-sharing tools to steal passwords through fake sign-in pages.",
            ),
            Email(
                "Science Fair Volunteer Schedule",
                "Student Activities",
                "activities@school.edu",
                "Thank you for volunteering. Your assigned booth and timing are attached in the PDF schedule.",
                "Attachment: schedule.pdf",
                "safe",
                "Expected sender, context matches school activity, and PDF is routine.",
                "A normal PDF from a relevant sender is far less suspicious than an unexpected executable or archive.",
            ),
            Email(
                "Final Warning: Mailbox Storage Full",
                "Mail Admin",
                "support@micros0ft-mail.com",
                "Your mailbox has exceeded storage. Click below to keep receiving messages or your account will be disabled today.",
                "http://microsoft-storage-help.com/reset",
                "phishing",
                "Brand impersonation, zero replacing the o, and a suspicious non-HTTPS link.",
                "Brand spoofing and urgent account threats are classic phishing tactics designed to rush the victim.",
            ),
            Email(
                "Project Feedback From Your Teacher",
                "Ms. Alvarez",
                "malvarez@school.edu",
                "I reviewed your presentation draft. Please check the comments in the classroom drive before Monday.",
                "drive.school.edu/classroom",
                "safe",
                "Clear academic context and consistent internal domain.",
                "Relevant school context and a matching domain are strong signs the message is legitimate.",
            ),
            Email(
                "Contest Prize Claim Confirmation",
                "Awards Center",
                "rewards@winner-notify.org",
                "Congratulations! You were selected for a laptop giveaway. Confirm your school login to release shipment.",
                "https://winner-notify.org/claim",
                "phishing",
                "Unexpected prize offer requesting credentials.",
                "Unexpected rewards combined with login requests are social engineering red flags.",
            ),
            Email(
                "Team Practice Canceled",
                "Coach Daniels",
                "daniels@school.edu",
                "Today's practice is canceled because of weather. We will resume on Tuesday at the usual time.",
                "",
                "safe",
                "Simple informational message from a familiar sender.",
                "Short, context-appropriate notices without suspicious links or pressure are often legitimate.",
            ),
            Email(
                "Invoice Attached For Review",
                "Procurement Desk",
                "billing@vendor-invoicing.cc",
                "Please review the attached invoice and process payment by end of day. Late action may incur penalties.",
                "Attachment: invoice.scr",
                "phishing",
                "Screen saver executable attachment is dangerous and unrelated to invoices.",
                "Executables disguised as business files are a high-risk phishing and malware indicator.",
            ),
            Email(
                "Password Reset Requested",
                "Identity Service",
                "noreply@accounts.school.edu",
                "A password reset was requested for your student portal. If this was not you, ignore this message and contact support.",
                "https://accounts.school.edu/reset",
                "safe",
                "Legitimate domain and no pressure to reveal credentials directly by email.",
                "Legitimate security emails usually offer guidance without threatening immediate punishment.",
            ),
            Email(
                "Student Refund Available",
                "Bursar Office",
                "refunds@school-refunds.net",
                "Your tuition refund is ready. Submit your portal credentials now so finance can release payment today.",
                "https://school-refunds.net/refund",
                "phishing",
                "The sender uses an unofficial domain and asks for credentials to release money.",
                "Financial bait plus credential theft is a common phishing combination.",
            ),
            Email(
                "Updated Exam Room Assignment",
                "Exams Office",
                "examoffice@school.edu",
                "Your economics exam has been moved to Building C, Room 204. Please arrive 15 minutes early.",
                "",
                "safe",
                "The message is informational, relevant, and comes from the proper school domain.",
                "Legitimate administrative notices typically provide simple logistics without suspicious requests.",
            ),
            Email(
                "Voice Message Waiting",
                "Voicemail Service",
                "notify@voice-mailsecure.com",
                "A new voicemail has been received. Listen now by opening the attached audio player update.",
                "Attachment: voicemail_update.exe",
                "phishing",
                "The sender is suspicious and the attachment is an executable disguised as an update.",
                "Executable files sent by email should be treated as dangerous unless fully verified.",
            ),
            Email(
                "Debate Club Meeting Agenda",
                "Debate Club",
                "debateclub@school.edu",
                "Here is the agenda for tomorrow's meeting. We will vote on topics and assign speakers.",
                "docs.school.edu/debate/agenda",
                "safe",
                "The content is expected for a club email and uses a school-hosted document link.",
                "Expected communication from a known group is safer when the link points to a trusted platform.",
            ),
            Email(
                "Security Update Required Immediately",
                "Admin Team",
                "support@secure-schoolhelp.com",
                "Install the new protection patch within 10 minutes or your device will be blocked from the network.",
                "https://secure-schoolhelp.com/update",
                "phishing",
                "The deadline is aggressive and the domain is not the official school IT domain.",
                "Fake IT updates often pressure users to install malware or enter passwords quickly.",
            ),
            Email(
                "Counselor Appointment Reminder",
                "Student Support",
                "supportservices@school.edu",
                "Reminder: your counselor appointment is scheduled for Wednesday at 11:30 AM in Office 12.",
                "",
                "safe",
                "No suspicious request is made and the sender address matches a real school service.",
                "Legitimate reminders usually stick to date, time, and place without asking for sensitive data.",
            ),
            Email(
                "Shared Spreadsheet Needs Approval",
                "Google Workspace",
                "drive-share@googledrive-access.io",
                "A confidential spreadsheet has been shared with you. Sign in immediately to review permissions.",
                "https://googledrive-access.io/open",
                "phishing",
                "The service name is imitated with a fake domain and it pushes urgent sign-in.",
                "Phishing frequently copies cloud tools because users are used to clicking shared file alerts.",
            ),
            Email(
                "Bus Route Delay Notice",
                "Transportation Office",
                "transport@school.edu",
                "Route 5 will arrive 20 minutes late this afternoon because of road construction.",
                "",
                "safe",
                "The message contains a normal operational update with no request for credentials or downloads.",
                "Simple service alerts from official school channels are usually legitimate.",
            ),
            Email(
                "Charity Donation Match Today",
                "Community Outreach",
                "donate@community-helpdesk.org",
                "Your school is matching donations today only. Log in with your student account to make your gift count.",
                "https://community-helpdesk.org/match",
                "phishing",
                "An external organization should not require your student account to process a donation.",
                "Attackers use emotional topics and urgency to lower skepticism and capture passwords.",
            ),
            Email(
                "Yearbook Photo Submission Deadline",
                "Yearbook Committee",
                "yearbook@school.edu",
                "Submit your club photos by Friday using the media folder linked below.",
                "media.school.edu/yearbook",
                "safe",
                "The sender and link are consistent with a normal school media workflow.",
                "Trusted internal links and clear context are strong indicators of a safe message.",
            ),
        ]

    def start_new_game(self):
        self.score = 0
        self.level = 1
        self.streak = 0
        self.timer_limit = 14.0
        self.feedback = ""
        self.feedback_timer = 0.0
        self.transition = 1.0
        self.review_active = False
        self.review_title = ""
        self.review_lines = []
        self.state = MENU
        self.prepare_deck()

    def prepare_deck(self):
        self.deck = random.sample(self.all_emails, len(self.all_emails))
        self.email_index = -1
        self.next_email()

    def next_email(self):
        self.email_index += 1
        if self.email_index >= len(self.deck):
            self.prepare_deck()
            return

        self.current_email = self.deck[self.email_index]
        self.time_left = self.timer_limit
        self.transition = 0.0
        self.review_active = False

    def verdict_label(self, verdict):
        return "PHISHING" if verdict == "phishing" else "SAFE"

    def build_review(self, email, guess, correct, timed_out=False):
        actual_label = self.verdict_label(email.verdict)
        chosen_label = "NO ANSWER" if timed_out else self.verdict_label(guess)

        if email.is_phishing:
            opposite_reason = "Choosing SAFE would be wrong because this message contains phishing indicators that could steal credentials or deliver malware."
        else:
            opposite_reason = "Choosing PHISHING would be wrong because the message matches a legitimate school context and does not show core phishing warning signs."

        lines = [f"Your choice: {chosen_label}", f"Correct answer: {actual_label}"]

        if timed_out:
            title = "Time Expired"
            color = self.palette["amber"]
            lines.append(f"Why {actual_label} is correct: {email.clue}")
            lines.append(f"Core lesson: {email.lesson}")
        elif correct:
            title = "Correct Analysis"
            color = self.palette["green"]
            lines.append(f"Why this is correct: {email.clue}")
            lines.append(f"Why the other choice would be wrong: {opposite_reason}")
            lines.append(f"Core lesson: {email.lesson}")
        else:
            title = "Incorrect Analysis"
            color = self.palette["red"]
            lines.append(f"Your mistake: You marked this email as {chosen_label}, but that misses the real indicators.")
            lines.append(f"Why your answer is wrong: {email.clue}")
            lines.append(f"Why {actual_label} is correct: {email.lesson}")

        self.review_title = title
        self.review_color = color
        self.review_lines = lines
        self.review_active = True

    def show_feedback(self, text, color):
        self.feedback = text
        self.feedback_color = color
        self.feedback_timer = 2.2

    def evaluate_answer(self, guess):
        if not self.current_email or self.review_active:
            return

        correct = guess == self.current_email.verdict
        if correct:
            self.streak += 1
            self.score += 100 + max(0, int(self.time_left * 8)) + (self.level - 1) * 25
            self.show_feedback("Correct classification. Review the explanation, then continue.", self.palette["green"])
            if self.streak % 3 == 0:
                self.level += 1
                self.timer_limit = max(6.0, self.timer_limit - 0.8)
        else:
            self.streak = 0
            self.show_feedback("Incorrect classification. Review the mistake and the explanation.", self.palette["red"])

        self.build_review(self.current_email, guess, correct)

    def continue_after_review(self):
        if not self.review_active:
            return

        self.review_active = False
        self.next_email()

    def handle_timeout(self):
        if not self.current_email or self.review_active:
            return

        self.time_left = 0
        self.streak = 0
        self.show_feedback("No answer submitted. Review the explanation, then continue.", self.palette["amber"])
        self.build_review(self.current_email, self.current_email.verdict, False, timed_out=True)

    def wrap_text(self, text, font, width):
        words = text.split()
        lines = []
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if font.size(candidate)[0] <= width:
                current = candidate
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    def handle_events(self):
        mouse_pos = pygame.mouse.get_pos()
        for button in [self.start_button, self.phishing_button, self.safe_button, self.continue_button]:
            button.update(mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if self.state == MENU:
                if self.start_button.is_clicked(event):
                    self.state = PLAYING
                    self.prepare_deck()
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.state = PLAYING
                    self.prepare_deck()

            elif self.state == PLAYING:
                if self.review_active:
                    if self.continue_button.is_clicked(event):
                        self.continue_after_review()
                    if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.continue_after_review()
                else:
                    if self.phishing_button.is_clicked(event):
                        self.evaluate_answer("phishing")
                    if self.safe_button.is_clicked(event):
                        self.evaluate_answer("safe")
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_p:
                            self.evaluate_answer("phishing")
                        elif event.key == pygame.K_s:
                            self.evaluate_answer("safe")

    def update(self, dt):
        self.pulse_time += dt

        if self.feedback_timer > 0:
            self.feedback_timer = max(0.0, self.feedback_timer - dt)

        if self.state == PLAYING:
            if self.review_active:
                self.transition = min(1.0, self.transition + dt * 3.0)
                return

            self.time_left -= dt
            if self.time_left <= 0:
                self.handle_timeout()

            self.transition = min(1.0, self.transition + dt * 3.0)

    def draw_background(self):
        draw_gradient_background(self.screen, self.palette["bg_top"], self.palette["bg_bottom"])
        draw_glow_circle(self.screen, (180, 120), 150, (0, 180, 255), 18)
        draw_glow_circle(self.screen, (1120, 180), 190, (0, 255, 170), 12)
        draw_glow_circle(self.screen, (980, 620), 220, (0, 110, 255), 10)

        for x in range(80, WIDTH, 160):
            alpha = 16 + int(8 * math.sin(self.pulse_time * 0.6 + x * 0.02))
            line_surface = pygame.Surface((2, HEIGHT), pygame.SRCALPHA)
            line_surface.fill((46, 120, 170, alpha))
            self.screen.blit(line_surface, (x, 0))

    def draw_metric_card(self, rect, label, value, accent):
        draw_rounded_panel(self.screen, rect, self.palette["panel_alt"], radius=20, shadow=True, border=self.palette["line"])
        pygame.draw.rect(self.screen, accent, (rect.x, rect.y, 6, rect.height), border_top_left_radius=20, border_bottom_left_radius=20)
        label_surf = self.fonts["small"].render(label, True, self.palette["muted"])
        value_surf = self.fonts["metric"].render(str(value), True, self.palette["text"])
        self.screen.blit(label_surf, (rect.x + 24, rect.y + 16))
        self.screen.blit(value_surf, (rect.x + 24, rect.y + 42))

    def draw_header(self):
        title = self.fonts["title"].render("PHISHGUARD ACADEMY", True, self.palette["text"])
        subtitle = self.fonts["small"].render("Analyze each email before it reaches employees.", True, self.palette["muted"])
        self.screen.blit(title, (70, 44))
        self.screen.blit(subtitle, (72, 86))

        self.draw_metric_card(pygame.Rect(760, 34, 140, 90), "SCORE", self.score, self.palette["cyan"])
        self.draw_metric_card(pygame.Rect(920, 34, 140, 90), "STREAK", self.streak, self.palette["amber"])
        self.draw_metric_card(pygame.Rect(1080, 34, 140, 90), "LEVEL", self.level, self.palette["green"])

    def draw_timer(self):
        panel = pygame.Rect(70, 610, 650, 64)
        draw_rounded_panel(self.screen, panel, self.palette["panel_alt"], radius=18, shadow=True, border=self.palette["line"])
        label = self.fonts["small"].render("THREAT WINDOW", True, self.palette["muted"])
        self.screen.blit(label, (panel.x + 22, panel.y + 10))

        bar_rect = pygame.Rect(panel.x + 22, panel.y + 32, panel.width - 44, 14)
        pygame.draw.rect(self.screen, (18, 31, 48), bar_rect, border_radius=10)
        ratio = clamp(self.time_left / self.timer_limit if self.timer_limit else 0, 0.0, 1.0)
        fill_width = max(14, int(bar_rect.width * ratio))
        fill_rect = pygame.Rect(bar_rect.x, bar_rect.y, fill_width, bar_rect.height)
        color = self.palette["green"] if ratio > 0.55 else self.palette["amber"] if ratio > 0.25 else self.palette["red"]
        pygame.draw.rect(self.screen, color, fill_rect, border_radius=10)

        timer_text = self.fonts["body"].render(f"{self.time_left:04.1f}s", True, self.palette["text"])
        self.screen.blit(timer_text, (panel.right - 104, panel.y + 18))

    def draw_email_panel(self):
        slide = int((1.0 - self.transition) * 90)
        alpha = int(255 * self.transition)
        panel_rect = pygame.Rect(70, 150 + slide, 1090, 430)

        email_surface = pygame.Surface((panel_rect.width, panel_rect.height), pygame.SRCALPHA)
        draw_rounded_panel(email_surface, email_surface.get_rect(), self.palette["panel"], radius=28, shadow=False, border=self.palette["line"])

        topbar = pygame.Rect(0, 0, panel_rect.width, 62)
        pygame.draw.rect(email_surface, self.palette["panel_soft"], topbar, border_top_left_radius=28, border_top_right_radius=28)
        for i, color in enumerate([(255, 93, 111), (255, 188, 77), (39, 211, 134)]):
            pygame.draw.circle(email_surface, color, (34 + i * 24, 31), 7)

        sender_label = self.fonts["small"].render("FROM", True, self.palette["muted"])
        subject_label = self.fonts["small"].render("SUBJECT", True, self.palette["muted"])
        preview_label = self.fonts["small"].render("LINK / ATTACHMENT", True, self.palette["muted"])

        email_surface.blit(subject_label, (42, 90))
        email_surface.blit(self.fonts["title"].render(self.current_email.subject, True, self.palette["text"]), (42, 114))
        email_surface.blit(sender_label, (42, 168))
        email_surface.blit(
            self.fonts["body"].render(
                f"{self.current_email.sender}  <{self.current_email.sender_address}>", True, self.palette["text"]
            ),
            (42, 194),
        )

        body_lines = self.wrap_text(self.current_email.message, self.fonts["body"], 820)
        body_y = 254
        for line in body_lines:
            line_surf = self.fonts["body"].render(line, True, (214, 228, 243))
            email_surface.blit(line_surf, (42, body_y))
            body_y += 34

        if self.current_email.link_preview:
            email_surface.blit(preview_label, (42, body_y + 18))
            link_rect = pygame.Rect(42, body_y + 46, 690, 54)
            pygame.draw.rect(email_surface, (10, 20, 32), link_rect, border_radius=16)
            pygame.draw.rect(email_surface, self.palette["line"], link_rect, width=1, border_radius=16)
            preview_color = self.palette["amber"] if self.current_email.is_phishing else self.palette["cyan"]
            preview_text = self.fonts["body"].render(self.current_email.link_preview, True, preview_color)
            email_surface.blit(preview_text, (60, body_y + 60))

        tips_rect = pygame.Rect(780, 90, 260, 260)
        pygame.draw.rect(email_surface, (10, 20, 32), tips_rect, border_radius=20)
        pygame.draw.rect(email_surface, self.palette["line"], tips_rect, width=1, border_radius=20)
        badge = self.fonts["small"].render("ANALYST CHECKLIST", True, self.palette["cyan"])
        email_surface.blit(badge, (804, 112))
        tips = [
            "Inspect sender domain",
            "Check for urgent threats",
            "Hover over strange links",
            "Question unexpected files",
            "Look for spelling tricks",
        ]
        tip_y = 152
        for tip in tips:
            pygame.draw.circle(email_surface, self.palette["cyan"], (816, tip_y + 9), 4)
            tip_surf = self.fonts["small"].render(tip, True, self.palette["muted"])
            email_surface.blit(tip_surf, (832, tip_y))
            tip_y += 34

        email_surface.set_alpha(alpha)
        self.screen.blit(email_surface, panel_rect.topleft)

    def draw_feedback(self):
        if self.feedback_timer <= 0 or not self.feedback:
            return

        fade = clamp(self.feedback_timer / 2.2, 0.0, 1.0)
        panel = pygame.Rect(70, 580, 1090, 58)
        overlay = pygame.Surface((panel.width, panel.height), pygame.SRCALPHA)
        pygame.draw.rect(overlay, (*self.feedback_color, int(24 * fade)), overlay.get_rect(), border_radius=16)
        pygame.draw.rect(overlay, (*self.feedback_color, int(140 * fade)), overlay.get_rect(), width=2, border_radius=16)
        text_surf = self.fonts["small"].render(self.feedback, True, self.palette["text"])
        overlay.blit(text_surf, (20, 18))
        self.screen.blit(overlay, panel.topleft)

    def draw_review_overlay(self):
        if not self.review_active:
            return

        panel = pygame.Rect(180, 170, 920, 470)
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 135))
        self.screen.blit(dim, (0, 0))

        draw_rounded_panel(self.screen, panel, self.palette["panel"], radius=30, shadow=True, border=self.review_color)
        ribbon = pygame.Rect(panel.x, panel.y, panel.width, 10)
        pygame.draw.rect(self.screen, self.review_color, ribbon, border_top_left_radius=30, border_top_right_radius=30)

        title = self.fonts["title"].render(self.review_title, True, self.palette["text"])
        self.screen.blit(title, (panel.x + 36, panel.y + 34))

        y = panel.y + 106
        for line in self.review_lines:
            wrapped = self.wrap_text(line, self.fonts["body"], panel.width - 72)
            for part in wrapped:
                surf = self.fonts["body"].render(part, True, self.palette["text"])
                self.screen.blit(surf, (panel.x + 36, y))
                y += 32
            y += 12

        foot = self.fonts["small"].render("Press ENTER or click continue for the next email.", True, self.palette["muted"])
        self.screen.blit(foot, (panel.x + 36, panel.bottom - 58))
        self.continue_button.draw(self.screen, self.fonts)

    def draw_menu(self):
        hero_rect = pygame.Rect(140, 120, 1000, 470)
        draw_rounded_panel(self.screen, hero_rect, self.palette["panel"], radius=36, shadow=True, border=self.palette["line"])

        tag = self.fonts["small"].render("PHISHING AWARENESS SIMULATION", True, self.palette["cyan"])
        self.screen.blit(tag, (190, 170))

        title1 = self.fonts["hero"].render("Protect the Inbox.", True, self.palette["text"])
        title2 = self.fonts["hero"].render("Stop Phishing Fast.", True, self.palette["text"])
        self.screen.blit(title1, (186, 210))
        self.screen.blit(title2, (186, 270))

        desc = [
            "Review incoming emails as a security analyst.",
            "Classify each message as PHISHING or SAFE before time runs out.",
            "Earn points for accurate decisions and keep improving through escalating threat waves.",
        ]
        y = 360
        for line in desc:
            surf = self.fonts["subtitle"].render(line, True, self.palette["muted"])
            self.screen.blit(surf, (190, y))
            y += 38

        right_card = pygame.Rect(780, 180, 260, 250)
        draw_rounded_panel(self.screen, right_card, self.palette["panel_alt"], radius=28, shadow=False, border=self.palette["line"])
        scan = self.fonts["small"].render("MISSION OBJECTIVES", True, self.palette["amber"])
        self.screen.blit(scan, (810, 208))
        objectives = [
            "Detect fake bank alerts",
            "Spot dangerous attachments",
            "Catch misspelled domains",
            "Handle pressure tactics",
        ]
        obj_y = 250
        for item in objectives:
            pygame.draw.circle(self.screen, self.palette["amber"], (822, obj_y + 8), 4)
            surf = self.fonts["small"].render(item, True, self.palette["text"])
            self.screen.blit(surf, (838, obj_y))
            obj_y += 36

        self.start_button.draw(self.screen, self.fonts)
        foot = self.fonts["small"].render("Press ENTER to begin", True, self.palette["muted"])
        self.screen.blit(foot, foot.get_rect(center=(WIDTH // 2, 632)))

    def draw_playing(self):
        self.draw_header()
        self.draw_email_panel()
        self.draw_timer()
        self.phishing_button.draw(self.screen, self.fonts)
        self.safe_button.draw(self.screen, self.fonts)
        self.draw_feedback()
        self.draw_review_overlay()

    def draw(self):
        self.draw_background()

        if self.state == MENU:
            self.draw_menu()
        elif self.state == PLAYING:
            self.draw_playing()

        pygame.display.flip()

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()
