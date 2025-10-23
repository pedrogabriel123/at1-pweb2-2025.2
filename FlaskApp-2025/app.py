from flask import Flask, request, jsonify, abort
from models.Usuario import Usuario
from models.InstituicaoEnsino import InstituicaoEnsino
from helpers.data import getInstituicoesEnsino, saveInstituicoesEnsino
from pathlib import Path
import json

app = Flask(__name__)

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / 'data'
USERS_FILE = DATA_DIR / 'usuarios.json'
IES_FILE = DATA_DIR / 'instituicoesensino.json'

def read_json_file(file_path):
    """Lê um arquivo JSON e retorna seu conteúdo."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def write_json_file(file_path, data):
    """Escreve dados em um arquivo JSON."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.get('/')
def index():
    return {'versao': '2.0.0'}, 200


### Usuarios CRUD (arquivo JSON)


@app.get('/usuarios')
def get_usuarios():
    users = read_json_file(USERS_FILE)
    return jsonify(users), 200


@app.get('/usuarios/<int:uid>')
def get_usuario(uid: int):
    users = read_json_file(USERS_FILE)
    user = next((u for u in users if u.get('id') == uid), None)
    if user is None:
        return {'error': 'Usuario não encontrado'}, 404
    return jsonify(user), 200


@app.post('/usuarios')
def create_usuario():
    data = request.get_json()
    if not data or not data.get('nome') or not data.get('cpf') or not data.get('nascimento'):
        return {'error': 'payload inválido, campos obrigatórios: nome, cpf, nascimento'}, 400

    users = read_json_file(USERS_FILE)
    next_id = max((u.get('id', 0) for u in users), default=0) + 1
    new_user = {'id': next_id, 'nome': data['nome'], 'cpf': data['cpf'], 'nascimento': data['nascimento']}
    users.append(new_user)
    write_json_file(USERS_FILE, users)
    return jsonify(new_user), 201


@app.put('/usuarios/<int:uid>')
def update_usuario(uid: int):
    data = request.get_json()
    if not data:
        return {'error': 'payload inválido'}, 400
    users = read_json_file(USERS_FILE)
    for i, u in enumerate(users):
        if u.get('id') == uid:
            # Atualiza apenas campos permitidos
            for k in ('nome', 'cpf', 'nascimento'):
                if k in data:
                    u[k] = data[k]
            users[i] = u
            write_json_file(USERS_FILE, users)
            return jsonify(u), 200
    return {'error': 'Usuario não encontrado'}, 404


@app.delete('/usuarios/<int:uid>')
def delete_usuario(uid: int):
    users = read_json_file(USERS_FILE)
    new_users = [u for u in users if u.get('id') != uid]
    if len(new_users) == len(users):
        return {'error': 'Usuario não encontrado'}, 404
    write_json_file(USERS_FILE, new_users)
    return '', 204


### Instituições de Ensino CRUD (arquivo JSON)


@app.get('/instituicoesensino')
def list_instituicoes():
    ies = getInstituicoesEnsino()
    ies_json = [ie.to_json() for ie in ies]
    return jsonify(ies_json), 200


@app.get('/instituicoesensino/<codigo>')
def get_instituicao_by_codigo(codigo: str):
    ies = getInstituicoesEnsino()
    ie = next((i for i in ies if str(i.codigo) == str(codigo)), None)
    if ie is None:
        return {'error': 'Instituição não encontrada'}, 404
    return jsonify(ie.to_json()), 200


@app.post('/instituicoesensino')
def create_instituicao():
    data = request.get_json()
    if not data or not data.get('codigo') or not data.get('nome'):
        return {'error': 'payload inválido, campos obrigatórios: codigo, nome'}, 400
    ies = getInstituicoesEnsino()
    # evitar duplicatas por codigo
    if any(str(i.codigo) == str(data['codigo']) for i in ies):
        return {'error': 'Instituição com esse codigo já existe'}, 409
    ie = InstituicaoEnsino.from_json(data)
    ies.append(ie)
    saveInstituicoesEnsino(ies)
    return jsonify(ie.to_json()), 201


@app.put('/instituicoesensino/<codigo>')
def update_instituicao(codigo: str):
    data = request.get_json()
    if not data:
        return {'error': 'payload inválido'}, 400
    ies = getInstituicoesEnsino()
    for i, inst in enumerate(ies):
        if str(inst.codigo) == str(codigo):
            # Atualiza campos permissíveis
            for k in ('nome', 'co_uf', 'co_municipio', 'qt_mat_bas', 'qt_mat_prof', 'qt_mat_eja', 'qt_mat_esp'):
                if k in data:
                    setattr(inst, k, data[k])
            ies[i] = inst
            saveInstituicoesEnsino(ies)
            return jsonify(inst.to_json()), 200
    return {'error': 'Instituição não encontrada'}, 404


@app.delete('/instituicoesensino/<codigo>')
def delete_instituicao(codigo: str):
    ies = getInstituicoesEnsino()
    new_ies = [i for i in ies if str(i.codigo) != str(codigo)]
    if len(new_ies) == len(ies):
        return {'error': 'Instituição não encontrada'}, 404
    saveInstituicoesEnsino(new_ies)
    return '', 204


if __name__ == '__main__':
    # Permite executar `python app.py` para iniciar o servidor em modo de desenvolvimento
    app.run(debug=True)
