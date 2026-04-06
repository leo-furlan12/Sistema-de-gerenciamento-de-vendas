# 🛒 Sistema de Gerenciamento de Vendas

Sistema web desenvolvido em **Python** com **Flask** para controle de vendas, cadastros e visualização de dados (Dashboard).

## 🚀 Funcionalidades
* **Autenticação**: Sistema de login e registro de usuários.
* **Dashboard**: Visualização rápida dos principais indicadores de vendas.
* **Vendas**: Registro completo de transações.
* **Cadastro**: Gerenciamento de produtos e clientes.
* **Visualização**: Listagem detalhada dos registros do banco de dados.

## 🛠️ Tecnologias Utilizadas
* **Back-end**: Python + Flask
* **Banco de Dados**: MySQL (via mysql-connector)
* **Front-end**: HTML5, CSS3 (Templates Jinja2)
* **Segurança**: Variáveis de ambiente (`python-dotenv`)

## 📦 Como rodar o projeto localmente

### 1. Clonar o repositório
```bash
git clone [https://github.com/leo-furlan12/Sistema-de-gerenciamento-de-vendas.git](https://github.com/leo-furlan12/Sistema-de-gerenciamento-de-vendas.git)
cd Sistema-de-gerenciamento-de-vendas
```


### 2. Criar e ativar o ambiente virtual
```bash
python3 -m venv venv
source venv/bin/activate
```


### 3. Instalar as dependências
```bash
pip install -r requirements.txt
```


### 4. Configurar as Variáveis de Ambiente
Crie um arquivo .env na raiz do projeto com base no arquivo .env.example:
```bash
DB_HOST=localhost
DB_USER=seu_usuario
DB_PASS=sua_senha
DB_NAME=Sistema_de_vendas
SECRET_KEY=sua_chave_secreta
```


### 5. Executar a aplicação
```bash
python app.py
```


Desenvolvido por Leonardo Furlan
