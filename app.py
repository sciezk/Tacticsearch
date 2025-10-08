import streamlit as st
import chess.pgn
import chess.engine
import chess.svg
import tempfile
import os
import base64

# Configuración
STOCKFISH_PATH = "/usr/games/stockfish"
UMBRAL_TACTICO = 1.5  # Diferencia de evaluación para considerar táctica

st.title("TacticFinder - Análisis de Tácticas en PGN")
uploaded_file = st.file_uploader("Sube tu archivo PGN", type=["pgn"])
modo = st.selectbox("Selecciona el tipo de táctica a detectar", ["realizadas", "omitidas"])

def svg_to_base64(svg_data):
    return base64.b64encode(svg_data.encode("utf-8")).decode("utf-8")

if uploaded_file:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pgn") as temp_pgn:
        temp_pgn.write(uploaded_file.read())
        temp_pgn_path = temp_pgn.name

    engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)

    st.success("Archivo cargado correctamente. Iniciando análisis...")

    fen_list = []
    soluciones = []
    svg_boards = []

    with open(temp_pgn_path) as pgn:
        partida_id = 1
        while True:
            game = chess.pgn.read_game(pgn)
            if game is None:
                break

            board = game.board()
            jugada_id = 1
            for move in game.mainline_moves():
                info_antes = engine.analyse(board, chess.engine.Limit(depth=15))
                eval_antes = info_antes["score"].white().score(mate_score=10000)

                board.push(move)
                info_despues = engine.analyse(board, chess.engine.Limit(depth=15))
                eval_despues = info_despues["score"].white().score(mate_score=10000)
                board.pop()

                if eval_antes is None or eval_despues is None:
                    board.push(move)
                    jugada_id += 1
                    continue

                diferencia = abs(eval_despues - eval_antes)
                if diferencia >= UMBRAL_TACTICO:
                    if modo == "realizadas":
                        board.push(move)
                        fen = board.fen()
                        fen_list.append(fen)
                        svg_boards.append(chess.svg.board(board=board))
                        info = engine.analyse(board, chess.engine.Limit(depth=15))
                        mejor = info.get("pv", [None])[0]
                        soluciones.append(f"Partida {partida_id}, Jugada {jugada_id}: {mejor}")
                    elif modo == "omitidas":
                        info = engine.analyse(board, chess.engine.Limit(depth=15), multipv=3)
                        mejores = [i["pv"][0] for i in info if "pv" in i]
                        if move not in mejores:
                            fen = board.fen()
                            fen_list.append(fen)
                            svg_boards.append(chess.svg.board(board=board))
                            soluciones.append(f"Partida {partida_id}, Jugada {jugada_id}: {mejores[0] if mejores else 'N/A'}")
                        board.push(move)
                else:
                    board.push(move)
                jugada_id += 1
            partida_id += 1

    engine.quit()

    st.subheader("Posiciones tácticas detectadas")
    for i, svg in enumerate(svg_boards):
        b64 = svg_to_base64(svg)
        st.markdown(f'<img src="data:image/svg+xml;base64,{b64}" alt="FEN: {fen_list[i]}" width="400"/>', unsafe_allow_html=True)
        st.caption(f"FEN: {fen_list[i]}")

    st.subheader("Jugadas sugeridas por Stockfish")
    for sol in soluciones:
        st.text(sol)

    # Descargar resultados
    fen_txt = "\n".join(fen_list)
    sol_txt = "\n".join(soluciones)

    st.download_button("Descargar FENs", fen_txt, file_name="tacticas_fen.txt")
    st.download_button("Descargar soluciones", sol_txt, file_name="soluciones.txt")
