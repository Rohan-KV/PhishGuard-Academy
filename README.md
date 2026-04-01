# PhishGuard Academy

A cybersecurity awareness training game that simulates real-world phishing detection scenarios.

## 🎮 About

PhishGuard Academy is an educational game designed to teach players how to identify phishing emails and safe messages. As a security analyst, you must classify incoming emails as either **PHISHING** or **SAFE** before time runs out.

## 🚀 Features

- **22 Realistic Email Scenarios** - Learn to spot various phishing tactics including:
  - Urgent pressure tactics
  - Lookalike domains (e.g., `payrolI` vs `payroll`)
  - Dangerous attachments (`.exe`, `.scr`, `.zip`)
  - Brand impersonation
  - Suspicious links
  - Credential harvesting attempts

- **Progressive Difficulty** - Timer gets shorter as you build streaks
- **Instant Feedback** - Learn from mistakes with detailed explanations
- **Score System** - Earn points for correct classifications and speed
- **Beautiful UI** - Modern gradient design with smooth animations

## 📋 Requirements

- Python 3.8+
- pygame 2.0+

## 🛠️ Installation

1. Make sure you have Python installed
2. Install pygame:
   ```bash
   pip install pygame
   ```

## 🎯 How to Play

1. **Start the Game**
   - Run `python game.py`
   - Click "START ANALYSIS" or press ENTER/SPACE

2. **Analyze Emails**
   - Read each email carefully
   - Check the sender domain
   - Look for urgency or threats
   - Inspect links and attachments
   - Use the analyst checklist on the right

3. **Classify**
   - Press **P** or click "PHISHING" for suspicious emails
   - Press **S** or click "SAFE" for legitimate emails

4. **Learn**
   - After each classification, review the explanation
   - Learn why your answer was correct or incorrect
   - Understand the core lesson for each scenario

## 🎮 Controls

| Action | Keyboard | Mouse |
|--------|----------|-------|
| Start Game | ENTER / SPACE | Click START |
| Mark as Phishing | P | Click PHISHING button |
| Mark as Safe | S | Click SAFE button |
| Continue | ENTER / SPACE | Click CONTINUE |

## 📊 Scoring

- **Base Points**: 100 points per correct classification
- **Speed Bonus**: Up to 112 additional points based on remaining time
- **Level Bonus**: +25 points per level
- **Streak System**: Every 3 correct answers increases your level

## 🎓 Educational Value

This game teaches critical cybersecurity skills:
- **Domain Analysis** - Spot misspelled or fake domains
- **Attachment Safety** - Recognize dangerous file types
- **Social Engineering** - Identify manipulation tactics
- **Link Inspection** - Check for suspicious URLs
- **Pressure Recognition** - Resist urgency-based attacks

## 📁 Files

- `game.py` - Main game file
- `README.md` - This documentation

## 🏃 Running the Game

```bash
python game.py
```

## 📝 License

This is an educational project. Feel free to use and modify for learning purposes.

## 🙏 Acknowledgments

Built with [pygame](https://www.pygame.org/) - A Python library for game development.

---

**Stay vigilant. Protect the inbox. Stop phishing fast.** 🛡️
