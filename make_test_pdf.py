"""Genere un PDF vectoriel de test : page 1 = plan cote, page 2 = coupe cotee."""
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

PT_PAR_M = 40.0
L, W, H = 12.40, 7.30, 3.00
X0, Y0 = 60.0, 400.0


def cote_h(c, x1, x2, y, label):
    c.line(x1, y, x2, y)
    for x in (x1, x2):
        c.line(x, y - 4, x, y + 4)
    c.drawCentredString((x1 + x2) / 2, y + 6, label)


def cote_v(c, y1, y2, x, label):
    c.line(x, y1, x, y2)
    for y in (y1, y2):
        c.line(x - 4, y, x + 4, y)
    c.saveState()
    c.translate(x + 6, (y1 + y2) / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, label)
    c.restoreState()


c = canvas.Canvas("out/plan_test.pdf", pagesize=A4)

px1, py1 = X0, Y0
px2, py2 = X0 + L * PT_PAR_M, Y0 + W * PT_PAR_M
c.rect(px1, py1, px2 - px1, py2 - py1)
xp = X0 + 5.00 * PT_PAR_M
c.line(xp, py1 + 2, xp, py2 - 2)
cote_h(c, px1, px2, py1 - 30, "12.40 m")
cote_v(c, py1, py2, px2 + 30, "7.30 m")
cote_h(c, px1, xp, py2 + 20, "5.00 m")
c.showPage()

qx1, qy1 = 60.0, 400.0
qx2, qy2 = qx1 + L * PT_PAR_M, qy1 + H * PT_PAR_M
c.rect(qx1, qy1, qx2 - qx1, qy2 - qy1)
cote_h(c, qx1, qx2, qy1 - 30, "12.40 m")
cote_v(c, qy1, qy2, qx2 + 30, "3.00 m")
c.showPage()
c.save()
print("PDF de test genere : out/plan_test.pdf")
