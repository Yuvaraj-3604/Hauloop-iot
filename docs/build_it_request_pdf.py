from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = "/mnt/user-data/outputs/Hauloop-IoT-Server-Request.pdf"
RED, INK, GREY, LINE = colors.HexColor("#C8102E"), colors.HexColor("#1E293B"), colors.HexColor("#64748B"), colors.HexColor("#CBD5E1")
H = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=INK, spaceAfter=3)
SUB = ParagraphStyle("s", fontName="Helvetica", fontSize=9.5, textColor=GREY, leading=13)
SEC = ParagraphStyle("sec", fontName="Helvetica-Bold", fontSize=11, textColor=RED, spaceBefore=7, spaceAfter=3)
B = ParagraphStyle("b", fontName="Helvetica", fontSize=9, textColor=INK, leading=12)
C = ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, textColor=INK, leading=10.5)
CB = ParagraphStyle("cb", parent=C, fontName="Helvetica-Bold")
CG = ParagraphStyle("cg", parent=C, textColor=GREY, fontSize=8)


def table(rows, widths, header):
    data = [[Paragraph(h, CB) for h in header]] + [[Paragraph(str(x), CG if i == len(r) - 1 and header[-1].startswith("Example") else C)
                                                    for i, x in enumerate(r)] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


S = [
    Paragraph("Server request: Hauloop IoT device server", H),
    Paragraph("For the IT team. Please fill in the <b>Answer</b> column and send it back. "
              "Nothing on the existing production system will be changed.", SUB),
    Spacer(1, 4),
    Paragraph("1. What we want to run", SEC),
    Paragraph("A small Python service that receives data from our GPS trackers (Teltonika FMC920) over plain TCP, "
              "stores it in its own local database and shows it in our web app. The trackers connect over the "
              "mobile network (Airtel SIM), so the server must be reachable from the internet on <b>one TCP port</b>. "
              "Usage: about 200 MB RAM, under 1 GB disk, very low CPU and bandwidth.", B),

    Paragraph("2. Details we need", SEC),
    table([
        ["Server name / hostname", "", "HL-APP-01"],
        ["Operating system and version", "", "Win Server 2019 / Ubuntu 22.04"],
        ["Internal (LAN) IP address", "", "192.168.1.20"],
        ["Public IP address or domain name (static?)", "", "103.x.x.x (static)"],
        ["Is the server behind a router / firewall? Who manages it?", "", "Yes, FortiGate, IT team"],
        ["Free CPU / RAM / disk", "", "2 cores / 2 GB / 10 GB free"],
        ["Python 3.10 or newer installed? (or allowed to install)", "", "Yes, 3.11"],
        ["Ports already in use (netstat -ano / ss -tlnp)", "", "attach screenshot"],
        ["What production runs on it (web server, DB, Docker...)", "", "IIS + SQL Server"],
        ["How we get access (RDP / SSH), user account for us", "", "RDP, user: iotsvc"],
        ["Folder we may use", "", "D:\\hauloop-iot"],
        ["Maintenance window / contact person", "", "after 8 pm, Name, phone"],
    ], [70 * mm, 62 * mm, 42 * mm], ["Item", "Answer", "Example"]),

    Paragraph("3. What we will ask IT to do (only these)", SEC),
    table([
        ["1", "Open ONE inbound TCP port on the server firewall (proposed <b>15027</b>, or any free port you choose)."],
        ["2", "If the server is behind a router/firewall: forward that public port to the server's LAN IP, same port."],
        ["3", "Optional: allow our web app port (proposed <b>18000</b>) on the internal network only, not from the internet."],
        ["4", "Allow us to install the service as a separate Windows service / systemd unit under its own folder."],
    ], [10 * mm, 164 * mm], ["#", "Request"]),

    Paragraph("4. How we keep production safe", SEC),
    table([
        ["Separate folder and Python virtual environment", "No change to system Python or production packages."],
        ["Separate ports, chosen from free ports only", "Our ports are set in a config file; we avoid every port you list."],
        ["Own database file (SQLite) inside our folder", "Production databases are never read or written."],
        ["Separate service, can be stopped any time", "No restart of any production service is needed."],
        ["No outbound connections required", "The trackers connect in to us; we do not call other systems."],
        ["Tracker sends a duplicate copy only", "The tracker's main (cloud) server stays as it is."],
    ], [74 * mm, 100 * mm], ["Measure", "What it means"]),
    Spacer(1, 8),
    Paragraph("Quick test after setup: from outside the network, <b>Test-NetConnection &lt;public IP&gt; -Port 15027</b> "
              "(Windows) or <b>nc -vz &lt;public IP&gt; 15027</b> (Linux) should say the port is open.", SUB),
]

doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=13 * mm, bottomMargin=11 * mm,
                        title="Hauloop IoT - Server request", author="Hauloop")
doc.build(S)
print(OUT)
