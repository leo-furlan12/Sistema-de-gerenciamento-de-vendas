import os
import sys
from flask import Flask, render_template, request, redirect, url_for, session, send_file
from datetime import datetime 
import mysql.connector
import pandas as pd
from io import BytesIO
from dotenv import load_dotenv

# 1. CARREGAR VARIÁVEIS DE AMBIENTE
load_dotenv() 

# 2. FUNÇÃO PARA O PYINSTALLER (Caminhos de arquivos)
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# 3. CRIAR O APP (Com suporte ao PyInstaller)
app = Flask(__name__, 
            template_folder=resource_path('templates'),
            static_folder=resource_path('static'))

# 4. CONFIGURAR O APP
db_user = os.getenv("DB_USER")
db_pass = os.getenv("DB_PASS")
db_name = os.getenv("DB_NAME")
db_host = os.getenv("DB_HOST")

app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql://{db_user}:{db_pass}@{db_host}/{db_name}'
app.secret_key = os.getenv("SECRET_KEY")

# 5. FUNÇÃO DE CONEXÃO COM O BANCO
def conectar_db():
    return mysql.connector.connect(
        host=db_host,
        user=db_user,
        password=db_pass,
        database=db_name
    )

# --- ROTAS DO SISTEMA ---

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        conexao = conectar_db()
        cursor = conexao.cursor()
        sql = "SELECT * FROM usuarios WHERE email = %s AND senha=%s"
        cursor.execute(sql, (email, senha))
        usuario = cursor.fetchone()
        cursor.close()
        conexao.close()

        if usuario:
            session['usuario_id'] = usuario[0]
            return redirect(url_for('dashboard'))
        else:
            return render_template('index_login.html', erro="Email ou senha incorretos!")
    return render_template('index_login.html')

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method =='POST':
        nome = request.form.get('nome')
        nome_loja = request.form.get('nome_loja')
        email = request.form.get('email')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')

        if senha != confirmar_senha:
            return render_template('index_cadastro.html', erro="As senhas são diferentes!")

        conexao = conectar_db()
        cursor = conexao.cursor()
        sql = "INSERT INTO usuarios (nome, nome_loja, email, senha) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (nome, nome_loja, email, senha))
        conexao.commit()
        cursor.close()
        conexao.close()
        return redirect(url_for('login'))
    return render_template('index_cadastro.html')

@app.route('/dashboard')
def dashboard():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    
    id_loja = session['usuario_id']
    hoje = datetime.now()
    mes_atual, ano_atual = hoje.month, hoje.year

    conexao = conectar_db()
    cursor = conexao.cursor()

    cursor.execute("SELECT valor, quantidade, custo, estorno, data_venda FROM vendas WHERE usuario_id = %s", (id_loja,))
    vendas = cursor.fetchall()

    pedidos_mes, receita_mes, lucro_liquido_mes = 0, 0.0, 0.0

    for v in vendas:
        v_data = v[4]
        if v_data.month == mes_atual and v_data.year == ano_atual:
            v_valor, v_qtd, v_custo = float(v[0]), int(v[1]), float(v[2])
            v_estorno = float(v[3]) if v[3] is not None else 0.0
            v_tarifa = (6.5 * v_qtd) + (0.14 * v_valor * v_qtd)
            bruto_venda = (v_valor * v_qtd) + v_estorno
            liquido_venda = bruto_venda - (v_custo * v_qtd) - v_tarifa
            pedidos_mes += 1
            receita_mes += bruto_venda
            lucro_liquido_mes += liquido_venda

    cursor.execute("SELECT data_venda, produto, quantidade, valor FROM vendas WHERE usuario_id = %s ORDER BY data_venda DESC, id DESC LIMIT 5", (id_loja,))
    vendas_recentes_db = cursor.fetchall()
    vendas_recentes = [{'data': vr[0].strftime('%d/%m/%Y'), 'produto': vr[1], 'qtd': vr[2], 'valor': f"R$ {float(vr[3]):,.2f}"} for vr in vendas_recentes_db]

    cursor.close()
    conexao.close()

    str_receita = f"R$ {receita_mes:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    str_liquido = f"R$ {lucro_liquido_mes:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    return render_template('index_dashboard.html', total_vendas=pedidos_mes, receita_mes=str_receita, lucro_liquido=str_liquido, recentes=vendas_recentes)

@app.route('/nova_venda', methods=['GET','POST'])
def nova_venda():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    id_loja = session['usuario_id']

    if request.method == 'POST':
        data = request.form.get('data_venda')
        produto, qtd = request.form.get('Nome') or '', int(request.form.get('quantidade') or 0)
        valor, custo = float(request.form.get('Valor') or 0), float(request.form.get('custo') or 0)
        estorno = float(request.form.get('Estorno') or 0)

        conexao = conectar_db()
        cursor = conexao.cursor()
        sql = "INSERT INTO vendas (usuario_id, data_venda, produto, quantidade, valor, custo, estorno) VALUES (%s,%s,%s,%s,%s,%s,%s)"
        cursor.execute(sql, (id_loja, data, produto, qtd, valor, custo, estorno))
        conexao.commit()
        cursor.close()
        conexao.close()
        session['sucesso'] = "Venda registrada com sucesso!"
        return redirect(url_for('nova_venda'))
        
    mensagem_sucesso = session.pop('sucesso', None)
    return render_template('index_registrar_venda.html', sucesso=mensagem_sucesso, lucro_bruto="0,00", lucro_liquido="0,00", margem="0%")

@app.route('/historico')
def historico():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    id_loja = session['usuario_id']
    busca_nome = request.args.get('busca', '')
    data_inicio, data_fim = request.args.get('data_inicio', ''), request.args.get('data_fim', '')

    conexao = conectar_db()
    cursor = conexao.cursor()
    sql = "SELECT id, data_venda, produto, quantidade, valor, custo, estorno FROM vendas WHERE usuario_id = %s"
    valores = [id_loja]

    if busca_nome:
        sql += " AND produto LIKE %s"; valores.append(f"%{busca_nome}%")
    if data_inicio:
        sql += " AND data_venda >= %s"; valores.append(data_inicio)
    if data_fim:
        sql += " AND data_venda <= %s"; valores.append(data_fim)

    sql += " ORDER BY data_venda DESC, id DESC"
    cursor.execute(sql, tuple(valores))
    vendas_db = cursor.fetchall()
    
    lista_vendas = []
    t_qtd, t_custo, t_venda, t_estorno, t_tarifa, t_bruto, t_liquido = 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0

    for v in vendas_db:
        data, prod, qtd, vlr_u, cst_u = v[1].strftime('%d/%m/%Y'), v[2], int(v[3]), float(v[4]), float(v[5])
        est = float(v[6]) if v[6] is not None else 0.0
        cst_total = cst_u * qtd
        tarifa = (6.5 * qtd) + (0.14 * vlr_u * qtd)
        bruto = (vlr_u * qtd) + est
        liq = bruto - cst_total - tarifa

        t_qtd += qtd; t_custo += cst_total; t_venda += (vlr_u * qtd)
        t_estorno += est; t_tarifa += tarifa; t_bruto += bruto; t_liquido += liq

        lista_vendas.append({
            'id': v[0], 'data': data, 'produto': prod, 'quantidade': qtd,
            'custo': f"{cst_total:,.2f}", 'valor_unitario': f"{vlr_u:,.2f}", 'estorno': f"{est:,.2f}",
            'tarifa': f"{tarifa:,.2f}", 'bruto_linha': f"{bruto:,.2f}", 'liquido_linha': f"{liq:,.2f}"
        })

    cursor.close(); conexao.close()
    return render_template('index_vizualizar.html', vendas=lista_vendas, totais={'qtd': t_qtd, 'liquido': f"R$ {t_liquido:,.2f}"})

@app.route('/excluir_venda/<int:id>')
def excluir_venda(id):
    if 'usuario_id' not in session: return redirect(url_for('login'))
    conexao = conectar_db()
    cursor = conexao.cursor()
    cursor.execute("DELETE FROM vendas WHERE id = %s AND usuario_id = %s", (id, session['usuario_id']))
    conexao.commit()
    cursor.close(); conexao.close()
    return redirect(url_for('historico'))

@app.route('/exportar_excel')
def exportar_excel():
    if 'usuario_id' not in session: return redirect(url_for('login'))
    conexao = conectar_db()
    df = pd.read_sql("SELECT data_venda, produto, quantidade, valor, custo, estorno FROM vendas WHERE usuario_id = %s", conexao, params=(session['usuario_id'],))
    conexao.close()
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False)
    output.seek(0)
    return send_file(output, download_name="Relatorio.xlsx", as_attachment=True)

# 6. INICIALIZAÇÃO DO SERVIDOR (Sempre no final do arquivo!)
if __name__ == '__main__':
    app.run(debug=True)