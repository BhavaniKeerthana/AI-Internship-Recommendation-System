import smtplib

server = smtplib.SMTP("smtp.gmail.com", 587)
server.starttls()
server.login("bhavanikeerthana19@gmail.com", "Keerthana2005")

server.sendmail(
    "bhavanikeerthana19@gmail.com",
    "Subject: Test\n\nThis is a test email"
)

server.quit()

print("Email Sent")