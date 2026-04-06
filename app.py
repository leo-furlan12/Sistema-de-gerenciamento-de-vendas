from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime 

import mysql.connector


import pandas as pd
from io import BytesIO
from flask import send_file

import os
from dotenv import load_dotenv

load_dotenv() # Isso lê o arquivo .env

# Em vez de escrever a senha, você usa o os.getenv
db_user = os.getenv("DB_USER")
db_pass = os.getenv("DB_PASS")
db_name = os.getenv("DB_NAME")

app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql://{db_user}:{db_pass}@localhost/{db_name}'
app.secret_key = os.getenv("SECRET_KEY")

import os
import sys

# --- BLOCO ESSENCIAL PARA O PYINSTALLER NO LINUX ---
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)
# ----------------------------------------------------

# Agora, ajuste a criação do app para usar o resource_path

# AJUSTE AQUI: Flask precisa saber onde estão os templates e static
# Usando o resource_path para que ele encontre dentro do executável
app = Flask(__name__, 
            template_folder=resource_path('templates'),
            static_folder=resource_path('static'))

# ... resto do seu código app.py ...


# Inicializa o aplicativo
app = Flask(__name__)

app.secret_key = '2004'



app.secret_key = os.getenv("SECRET_KEY")

def conectar_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        database=os.getenv("DB_NAME")
    )



# Rota da página inicial (Tela de Login)
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')

        conexao = conectar_db()
        cursor = conexao.cursor()

        sql = "SELECT * FROM usuarios WHERE email = %s AND senha=%s"
        valores = (email, senha)

        cursor.execute(sql, valores)

        usuario = cursor.fetchone()

        cursor.close()
        conexao.close()

        

        if usuario:

            session['usuario_id'] = usuario[0]

            print("\n" + "="*30)
            print("✅ LOGIN APROVADO! Entrando no sistema com o ID:", session['usuario_id'])
            print("="*30 + "\n")
            return redirect(url_for('dashboard'))
        
        else:
            # Se o usuário veio vazio (não achou no banco), manda o erro pra tela
            print("❌ ERRO: Tentativa de login falhou.")
            return render_template('index_login.html', erro="Email ou senha incorretos!")
        


    return render_template('index_login.html')




# Rota da tela de Cadastro
@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method =='POST':
        nome = request.form.get('nome')
        nome_loja = request.form.get('nome_loja')
        email = request.form.get('email')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')

        if senha != confirmar_senha:
            print("ERRO: As senhas são diferentes!!")
            return render_template('index_cadastro.html', erro="As senhas são diferente, tente novamente")

        conexao = conectar_db()
        cursor = conexao.cursor()

        sql = "INSERT INTO usuarios (nome, nome_loja, email, senha) VALUES (%s, %s, %s, %s)"
        valores = (nome, nome_loja, email, senha)

        cursor.execute(sql, valores)
        conexao.commit()

        cursor.close()
        conexao.close()


        print("\n" + "="*30)
        print(f"✅ SUCESSO! {nome} da loja '{nome_loja}' salvo no MySQL!")
        print("="*30 + "\n")


        return redirect(url_for('login'))



    return render_template('index_cadastro.html')








# Rota para o Dashboard
@app.route('/dashboard')
def dashboard():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    
    id_loja = session['usuario_id']
    from datetime import datetime
    hoje = datetime.now()
    mes_atual = hoje.month
    ano_atual = hoje.year

    conexao = conectar_db()
    cursor = conexao.cursor()

    # --- 1. BUSCA PARA OS CARDS (MÊS ATUAL) ---
    cursor.execute("SELECT valor, quantidade, custo, estorno, data_venda FROM vendas WHERE usuario_id = %s", (id_loja,))
    vendas = cursor.fetchall()

    pedidos_mes = 0
    receita_mes = 0.0
    lucro_liquido_mes = 0.0

    for v in vendas:
        v_data = v[4] 

        if v_data.month == mes_atual and v_data.year == ano_atual:
            v_valor = float(v[0])
            v_qtd = int(v[1])
            v_custo = float(v[2])
            v_estorno = float(v[3]) if v[3] is not None else 0.0
            
            v_tarifa = (6.5 * v_qtd) + (0.14 * v_valor * v_qtd)
            bruto_venda = (v_valor * v_qtd) + v_estorno
            liquido_venda = bruto_venda - (v_custo * v_qtd) - v_tarifa

            pedidos_mes += 1
            receita_mes += bruto_venda
            lucro_liquido_mes += liquido_venda

    # --- 2. BUSCA PARA A TABELA (ÚLTIMAS 5 VENDAS) ---
    # Importante: O cursor AINDA está aberto aqui!
    cursor.execute("""
        SELECT data_venda, produto, quantidade, valor 
        FROM vendas 
        WHERE usuario_id = %s 
        ORDER BY data_venda DESC, id DESC 
        LIMIT 5
    """, (id_loja,))
    vendas_recentes_db = cursor.fetchall()

    vendas_recentes = []
    for vr in vendas_recentes_db:
        vendas_recentes.append({
            'data': vr[0].strftime('%d/%m/%Y'),
            'produto': vr[1],
            'qtd': vr[2],
            'valor': f"R$ {float(vr[3]):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        })

    # --- 3. AGORA SIM FECHAMOS TUDO ---
    cursor.close()
    conexao.close()

    # FORMATAÇÃO PARA OS CARDS
    str_receita = f"R$ {receita_mes:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    str_liquido = f"R$ {lucro_liquido_mes:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    # O RETORNO: 
    return render_template('index_dashboard.html', 
                           total_vendas=pedidos_mes,
                           receita_mes=str_receita,
                           lucro_liquido=str_liquido,
                           recentes=vendas_recentes)
# Rota para registrar uma nova venda
# Rota para registrar uma nova venda
@app.route('/nova_venda', methods=['GET','POST'])
def nova_venda():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    id_loja = session['usuario_id']

    if request.method == 'POST':
        data = request.form.get('data_venda')
        produto = request.form.get('Nome') or '' 
        qtd = int(request.form.get('quantidade') or 0)
        valor = float(request.form.get('Valor') or 0)
        custo = float(request.form.get('custo') or 0)
        estorno = float(request.form.get('Estorno') or 0)

        # Salva no banco (para o seu relatório/histórico)
        conexao = conectar_db()
        cursor = conexao.cursor()
        sql = "INSERT INTO vendas (usuario_id, data_venda, produto, quantidade, valor, custo, estorno) VALUES (%s,%s,%s,%s,%s,%s,%s)"
        valores = (id_loja, data, produto, qtd, valor, custo, estorno)
        cursor.execute(sql, valores)
        conexao.commit()
        cursor.close()
        conexao.close()

        # Define a mensagem e RECARREGA a página (o que vai zerar os cards)
        session['sucesso'] = "Venda registrada com sucesso!"
        return redirect(url_for('nova_venda'))
        
    mensagem_sucesso = session.pop('sucesso', None)

    # MANDANDO TUDO ZERADO: Assim os cards sempre começam limpos
    return render_template('index_registrar_venda.html', 
                           sucesso=mensagem_sucesso,
                           lucro_bruto="0,00", 
                           lucro_liquido="0,00", 
                           margem="0%",
                           bruto_puro=0,      
                           liquido_puro=0)

# Rota para o histórico (a planilha)
@app.route('/historico')
def historico():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    id_loja = session['usuario_id']
    
    busca_nome = request.args.get('busca', '')
    data_inicio = request.args.get('data_inicio', '')
    data_fim = request.args.get('data_fim', '')

    conexao = conectar_db()
    cursor = conexao.cursor()
    
    sql = "SELECT id, data_venda, produto, quantidade, valor, custo, estorno FROM vendas WHERE usuario_id = %s"
    valores = [id_loja]

    if busca_nome:
        sql += " AND produto LIKE %s"
        valores.append(f"%{busca_nome}%")
        
    if data_inicio:
        sql += " AND data_venda >= %s"
        valores.append(data_inicio)
        
    if data_fim:
        sql += " AND data_venda <= %s"
        valores.append(data_fim)

    sql += " ORDER BY data_venda DESC, id DESC"
    
    cursor.execute(sql, tuple(valores))
    vendas_db = cursor.fetchall()
    
    lista_vendas = []
    t_qtd, t_custo, t_venda, t_estorno, t_tarifa, t_bruto, t_liquido = 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0

    for v in vendas_db:
        venda_id = v[0]
        data = v[1].strftime('%d/%m/%Y')
        prod = v[2]
        qtd = int(v[3])
        vlr_u = float(v[4])
        cst_u = float(v[5])
        est = float(v[6]) if v[6] is not None else 0.0

        # --- A MUDANÇA ESTÁ AQUI ---
        custo_total_venda = cst_u * qtd  # Multiplica o custo unitário pela quantidade
        # ---------------------------

        tarifa_venda = (6.5 * qtd) + (0.14 * vlr_u * qtd)
        bruto_venda = (vlr_u * qtd) + est
        liquido_venda = bruto_venda - custo_total_venda - tarifa_venda

        t_qtd += qtd
        t_custo += custo_total_venda
        t_venda += (vlr_u * qtd)
        t_estorno += est
        t_tarifa += tarifa_venda
        t_bruto += bruto_venda
        t_liquido += liquido_venda

        lista_vendas.append({
            'id': venda_id, 
            'data': data, 
            'produto': prod, 
            'quantidade': qtd,
            # AQUI: troquei 'cst_u' por 'custo_total_venda' para mostrar o valor cheio na tabela
            'custo': f"{custo_total_venda:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            'valor_unitario': f"{vlr_u:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            'estorno': f"{est:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            'tarifa': f"{tarifa_venda:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            'bruto_linha': f"{bruto_venda:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            'liquido_linha': f"{liquido_venda:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        })

    resumo_totais = {
        'qtd': t_qtd,
        'custo': f"R$ {t_custo:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        'venda': f"R$ {t_venda:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        'estorno': f"R$ {t_estorno:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        'tarifa': f"R$ {t_tarifa:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        'bruto': f"R$ {t_bruto:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        'liquido': f"R$ {t_liquido:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    }

    cursor.close()
    conexao.close()
    return render_template('index_vizualizar.html', vendas=lista_vendas, totais=resumo_totais)


@app.route('/excluir_venda/<int:id>')
def excluir_venda(id):
    # 1. Verifica se o usuário está logado
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    id_loja = session['usuario_id']

    try:
        # 2. Conecta ao banco de dados
        conexao = conectar_db()
        cursor = conexao.cursor()

        # 3. Executa a exclusão com trava de segurança por ID de usuário
        sql = "DELETE FROM vendas WHERE id = %s AND usuario_id = %s"
        cursor.execute(sql, (id, id_loja))

        # 4. Salva a alteração no banco
        conexao.commit()

        cursor.close()
        conexao.close()
        
        # 5. Redireciona de volta para o histórico com a lista atualizada
        return redirect(url_for('historico'))

    except Exception as e:
        print(f"Erro ao excluir venda: {e}")
        return "Erro interno ao tentar excluir a venda.", 500





@app.route('/exportar_excel')
def exportar_excel():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    id_loja = session['usuario_id']
    conexao = conectar_db()
    
    # Puxamos os dados brutos do banco
    query = "SELECT data_venda, produto, quantidade, valor, custo, estorno FROM vendas WHERE usuario_id = %s"
    df = pd.read_sql(query, conexao, params=(id_loja,))
    conexao.close()

    # --- TRATAMENTO DE DADOS (OPCIONAL) ---
    # Aqui a gente cria as colunas calculadas igual na tabela do HTML
    df['Tarifa'] = (6.5 * df['quantidade']) + (0.14 * df['valor'] * df['quantidade'])
    df['Lucro Bruto'] = (df['valor'] * df['quantidade']) + df['estorno']
    df['Lucro Líquido'] = df['Lucro Bruto'] - (df['custo'] * df['quantidade']) - df['Tarifa']

    # Criamos um arquivo na memória (para não precisar salvar no seu HD)
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Relatorio_Vendas')
    
    output.seek(0)

    return send_file(output, 
                     download_name="Relatorio.xlsx", 
                     as_attachment=True)



if __name__ == '__main__':
    # O debug=True faz o servidor reiniciar sozinho sempre que você salvar o código
    app.run(debug=True)