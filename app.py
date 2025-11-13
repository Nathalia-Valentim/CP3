from flask import Flask, render_template, request, redirect
import mysql.connector
from datetime import datetime

app = Flask(__name__)

# Conexão com o MySQL
try:
    conn = mysql.connector.connect(
        host='localhost',
        username='root',
        password='Fiap563503',
    )
except:
    print("Erro ao conectar ao banco de dados")
    exit(1)

cursor = conn.cursor(dictionary=True)

cursor.execute("CREATE DATABASE IF NOT EXISTS biblioteca")
cursor.execute("USE biblioteca")

# Criar tabela
cursor.execute("CREATE TABLE IF NOT EXISTS urls (id INT AUTO_INCREMENT PRIMARY KEY, code VARCHAR(50) NOT NULL UNIQUE, destination TEXT NOT NULL)")

# Criar tabela access_logs
cursor.execute("CREATE TABLE IF NOT EXISTS access_logs (id INT AUTO_INCREMENT PRIMARY KEY, url_id INT, ip VARCHAR(45), accessed_at DATETIME, FOREIGN KEY (url_id) REFERENCES urls(id))")

conn.commit()
cursor.close()

# Página inicial
@app.route('/')
def index():
    return render_template('index.html')

# Página Admin
@app.route('/admin')
def admin_list():
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM urls ORDER BY id DESC")
    urls = cursor.fetchall()
    cursor.close()
    return render_template('admin_list.html', urls=urls)

# Página de criação
@app.route('/admin/create', methods=['GET', 'POST'])
def admin_new():
    if request.method == 'POST':
        code = request.form['code']
        destination = request.form['destination']

        if code == '' or destination == '':
            return "Preencha todos os campos."

        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO urls (code, destination) VALUES (%s, %s)", (code, destination))
            conn.commit()
            cursor.close()
            return "URL encurtada com sucesso! <a href='/admin'>Voltar</a>"
        except:
            return "Erro ao salvar no banco."

    return render_template('admin_create.html')

# Exluir
@app.route('/admin/delete/<int:url_id>')
def admin_delete(url_id):
    try:
        cursor = conn.cursor()
        # Apaga primeiro os logs
        cursor.execute("DELETE FROM access_logs WHERE url_id = %s", (url_id,))
        # Apaga a URL - evita erro na exclusão
        cursor.execute("DELETE FROM urls WHERE id = %s", (url_id,))
        conn.commit()
        cursor.close()
        return redirect('/admin')
    except Exception as e:
        print("Erro ao excluir:", e)
        return "Erro ao excluir."
    
# Ver estatísticas simples
@app.route('/admin/stats/<int:url_id>')
def admin_stats(url_id):
    cursor = conn.cursor(dictionary=True)
    
    # URL específica
    cursor.execute("SELECT * FROM urls WHERE id = %s", (url_id,))
    url = cursor.fetchone()

    # Acessos regirtrados
    cursor.execute("SELECT * FROM access_logs WHERE url_id = %s", (url_id,))
    logs = cursor.fetchall()
    cursor.close()

    total = len(logs)
    return render_template('stats.html', url=url, logs=logs, total=total)

# Redirecionamento
@app.route('/<code>')
def redirect_code(code):
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM urls WHERE code = %s", (code,))
    result = cursor.fetchone()

    # Mostra um erro se o código não existir
    if not result:
        cursor.close()
        return render_template('error.html', message="Código não encontrado")

    # Registrar acesso
    ip = request.remote_addr
    cursor.execute("INSERT INTO access_logs (url_id, ip, accessed_at) VALUES (%s, %s, %s)",
                (result['id'], ip, datetime.now()))
    conn.commit()
    cursor.close()

    return redirect(result['destination'])

if __name__ == '__main__':
    app.run(debug=True)