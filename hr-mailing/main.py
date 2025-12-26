import pandas as pd
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

# Load emails (one column file)
df = pd.read_excel("company_details.xlsx", header=None, names=["email_id"])
# print(df['email_id'])
# # Your Gmail credentials
your_email = "sobiyashaikh2204@gmail.com"
your_app_password = "neuo stsz aeqs cmww"

# Email content
subject = "Application for Internship Opportunity - Computer Engineering Student"
body = """
Dear Hiring Team,

I hope this message finds you well.

My name is Sobiya Shaikh, and I am currently pursuing a Bachelor’s degree in Computer Engineering. With a strong foundation in full-stack development, blockchain, and AI integration, I have worked on impactful projects like a blockchain-based document platform, a real-time meeting assistant using React Native and Firebase, and AI-driven agents for smart automation.

I am seeking an internship opportunity where I can contribute my technical skills, collaborate with experienced professionals, and learn in a dynamic environment like yours.

Please find my resume attached for your consideration. I would be grateful for the opportunity to discuss how I can add value to your team.

Thank you for your time and consideration.

Warm regards,  
Sobiya Shaikh  
+91 9322616376  
sobiyashaikh2204@gmail.com  
https://www.linkedin.com/in/sobiyashaikh
"""

# Setup SMTP server
server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
server.login(your_email, your_app_password)

# Loop over emails
for email in df["email_id"].dropna():
    msg = MIMEMultipart()
    msg['From'] = your_email
    msg['To'] = email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, "plain"))

    # Attach resume
    with open("Resume_ozibook_internship.pdf", "rb") as f:
        resume = MIMEApplication(f.read(), Name="Sobiya_Shaikh_Resume.pdf")
        resume['Content-Disposition'] = 'attachment; filename="Sobiya_Shaikh_Resume.pdf"'
        msg.attach(resume)

    try:
        server.sendmail(your_email, email, msg.as_string())
        print(f"✅ Sent to {email}")
    except Exception as e:
        print(f"❌ Failed to send to {email}: {e}")

server.quit()
