from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from io import BytesIO
import re
from flask import Flask, jsonify, render_template, request, send_file
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

app = Flask(__name__)
app.json.ensure_ascii = False
CENT = Decimal('0.01')

def money(v):
    value = v.quantize(CENT, rounding=ROUND_HALF_UP)
    return 'R$ ' + f'{value:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

def decimal_value(value):
    try:
        v = Decimal(str(value).replace(',', '.'))
        if not v.is_finite():
            raise ValueError()
        return v
    except (InvalidOperation, ValueError):
        raise ValueError('Quantidade ou preço inválido.')

def calculate(payload):
    if not isinstance(payload, dict):
        raise ValueError('Dados inválidos.')
    name = str(payload.get('nome', '')).strip()
    if not name or len(name) > 120:
        raise ValueError('Informe um nome de até 120 caracteres.')
    entries = payload.get('lancamentos')
    if not isinstance(entries, list) or not 1 <= len(entries) <= 300:
        raise ValueError('Informe entre 1 e 300 lançamentos.')
    meeiro = payload.get('meeiro') is True
    descontar = payload.get('descontar') is True
    data = []
    total = Decimal('0')
    qtd_total = Decimal('0')
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError('Lançamento inválido.')
        try:
            d = datetime.strptime(item.get('data', ''), '%Y-%m-%d').date()
        except (ValueError, TypeError):
            raise ValueError('Confira as datas dos lançamentos.')
        q = decimal_value(item.get('quantidade'))
        p = decimal_value(item.get('preco'))
        if q <= 0 or q != q.to_integral_value() or p <= 0 or p.as_tuple().exponent < -2 or q > 1000000 or p > 1000000:
            raise ValueError('Use quantidades inteiras positivas e preços positivos com até 2 casas decimais.')
        subtotal = q*p
        total += subtotal
        qtd_total += q
        data.append({'data': d.strftime('%d/%m/%Y'), 'qtd': int(q), 'preco': money(p), 'subtotal': money(subtotal)})
    base = (total/2 if meeiro else total).quantize(CENT, rounding=ROUND_HALF_UP)
    preco_caixa = Decimal('0.80') if meeiro else Decimal('1.60')
    desconto = (qtd_total*preco_caixa if descontar else Decimal('0')).quantize(CENT, rounding=ROUND_HALF_UP)
    final = base-desconto
    if final < 0:
        raise ValueError('O desconto excede o valor da produção. Confira os lançamentos.')
    return dict(nome=name, lancamentos=data, meeiro=meeiro, descontar=descontar,
                qtd_total=int(qtd_total), total=money(total), base=money(base),
                preco_caixa=money(preco_caixa), desconto=money(desconto), final=money(final))

@app.get('/')
def home():
    return render_template('index.html')

@app.post('/api/relatorio')
def report():
    try:
        a = calculate(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify({'erro': str(exc)}), 400
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=(210*mm, 297*mm), rightMargin=17*mm, leftMargin=17*mm, topMargin=17*mm, bottomMargin=17*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='NameAcerto', parent=styles['Title'], fontName='Helvetica-Bold', fontSize=22, leading=28, textColor=colors.HexColor('#22654d'), alignment=TA_CENTER, spaceAfter=10))
    styles.add(ParagraphStyle(name='AcertoSmall', parent=styles['Normal'], fontSize=11, leading=15))
    styles.add(ParagraphStyle(name='AcertoRight', parent=styles['Normal'], fontSize=12, leading=17, alignment=TA_RIGHT))
    story = [Paragraph(a['nome'].replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'), styles['NameAcerto']), Paragraph('RELATÓRIO DE ACERTO', ParagraphStyle(name='subtitle', parent=styles['Normal'], alignment=TA_CENTER, textColor=colors.HexColor('#64748b'), fontSize=11, leading=15, spaceAfter=20)),]
    header = ['Data', 'Caixas', 'Preço/caixa', 'Subtotal']
    tabledata = [[Paragraph(t,styles['AcertoSmall']) for t in header]]
    for l in a['lancamentos']:
        tabledata.append([Paragraph(l['data'], styles['AcertoSmall']), Paragraph(str(l['qtd']),styles['AcertoRight']), Paragraph(l['preco'], styles['AcertoRight']), Paragraph(l['subtotal'], styles['AcertoRight'])])
    table = Table(tabledata, colWidths=[34*mm, 25*mm, 50*mm, 67*mm], repeatRows=1, hAlign='CENTER')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf1ed')),('TEXTCOLOR',(0,0),(-1,0),colors.HexColor('#163d32')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f8faf9')]),('BOTTOMPADDING',(0,0),(-1,-1),11),('TOPPADDING',(0,0),(-1,-1),11),('RIGHTPADDING',(0,0),(-1,-1),9),('LEFTPADDING',(0,0),(-1,-1),9),('ALIGN',(1,0),(-1,-1),'RIGHT'),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LINEBELOW',(0,0),(-1,0),0.8,colors.HexColor('#a9beb6')),('LINEBELOW',(0,1),(-1,-1),0.25,colors.HexColor('#e2e8f0'))]))
    story += [table,Spacer(1,14*mm)]
    summary = [('Soma total da produção', a['total'])]
    if a['meeiro']:
        summary += [('Total de caixas',str(a['qtd_total'])),('Parte do meeiro (50%)',a['base'])]
    if a['descontar']:
        summary += [(f"Desconto de embalagem ({a['preco_caixa']} por caixa)",'- '+a['desconto'])]
    summary.append(('TOTAL A PAGAR',a['final']))
    summary_rows = [[Paragraph(t, styles['AcertoSmall']), Paragraph(v,styles['AcertoRight'])] for t,v in summary]
    summ = Table(summary_rows,colWidths=[109*mm,67*mm],hAlign='CENTER')
    summ.setStyle(TableStyle([('BACKGROUND',(0,-1),(-1,-1),colors.HexColor('#eaf1ed')),('TOPPADDING',(0,0),(-1,-1),11),('BOTTOMPADDING',(0,0),(-1,-1),11),('LINEABOVE',(0,-1),(-1,-1),0.8,colors.HexColor('#266b54'))]))
    story += [KeepTogether([summ])]
    doc.build(story)
    buffer.seek(0)
    safe = re.sub(r'[^a-zA-Z0-9_-]+','_',a['nome']).strip('_') or 'fornecedor'
    return send_file(buffer,mimetype='application/pdf',as_attachment=True,download_name=f'Acerto_{safe}.pdf')

if __name__ == '__main__':
    app.run(debug=True)
