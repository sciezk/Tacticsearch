import streamlit as st
import chess.pgn
import chess.engine
import chess.svg
import os
from PIL import Image
import cairosvg
import tempfile
import shutil

st.set_page_config(page_title="Análisis de Tácticas PGN", layout="wide")
st.title("Análisis de Tácticas en Partidas PGN con Stockfish")

# Configuración
STOCKFISH_PATH = "/usr/games/stockfish"
UMBRAL_TACTICO = 1.5

modo = st.radio("Selecciona el tipo de táctica a detectar:", ["realizadas", "omitidas"])
uploaded_file = st.file_uploader("Sube tu archivo PGN", type=["pgn"])

if uploaded_file:
    with tempfile.TemporaryDirectory() as tmpdirname:
        pgn_path = os.path.join(tmpdirname, "partidas.pgn")
        with open(pgn_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        fen_output_file = os.path.join(tmpdirname, "tacticas_fen.txt")
        soluciones_file = os.path.join(tmpdirname, "soluciones.txt")
        imagenes_dir = os.path.join(tmpdirname, "imagenes_fen")
        os.makedirs(imagenes_dir, exist_ok=True)

        engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)

        def detectar_tactica(board, move):
            info_antes = engine.analyse(board, chess.engine.Limit(depth=15))
            eval_antes = info_antes["score"].white().score(mate_score=10000)

            board.push(move)
            info_despues = engine.analyse(board, chess.engine.Limit(depth=15))
            eval_despues = info_despues["score"].white().score(mate_score=10000)
            board.pop()

            if eval_antes is None or eval_despues is None:
                return False

            diferencia = abs(eval_despues - eval_antes)
            return diferencia >= UMBRAL_TACTICO

        def guardar_imagen_fen(board, nombre_archivo):
            svg = chess.svg.board(board=board)
            png_path = os.path.join(imagenes_dir, nombre_archivo)
            cairosvg.svg2png(bytestring=svg.encode('utf-8'), write_to=png_path)

        with open(pgn_path) as pgn, open(fen_output_file, "w") as salida_fen, open(soluciones_file, "w") as salida_sol:
            partida_id = 1
            while True:
                game = chess.pgn.read_game(pgn)
                if game is None:
                    break

                board = game.board()
                jugada_id = 1
                for move in game.mainline_moves():
                    if detectar_tactica(board, move):
                        if modo == "realizadas":
                            board.push(move)
                            fen = board.fen()
                            salida_fen.write(f"{fen}\n")
                            guardar_imagen_fen(board, f"partida{partida_id}_jugada{jugada_id}.png")

                            info = engine.analyse(board, chess.engine.Limit(depth=15))
                            mejor = info.get("pv", [None])[0]
                            salida_sol.write(f"Partida {partida_id}, Jugada {jugada_id}: {mejor}\n")

                        elif modo == "omitidas":
                            info = engine.analyse(board, chess.engine.Limit(depth=15), multipv=3)
                            mejores = [i["pv"][0] for i in info if "pv" in i]
                            if move not in mejores:
                                fen = board.fen()
                                salida_fen.write(f"{fen}\n")
                                guardar_imagen_fen(board, f"partida{partida_id}_jugada{jugada_id}.png")
                                salida_sol.write(f"Partida {partida_id}, Jugada {jugada_id}: {mejores[0] if mejores else 'N/A'}\n")
                            board.push(move)
                    else:
                        board.push(move)
                    jugada_id += 1
                partida_id += 1

        engine.quit()

        st.success("✅ Análisis completado.")
        st.download_button("Descargar FENs", data=open(fen_output_file, "rb").read(), file_name="tacticas_fen.txt")
        st.download_button("Descargar soluciones", data=open(soluciones_file, "rb").read(), file_name="soluciones.txt")

        zip_path = os.path.join(tmpdirname, "imagenes_fen.zip")
        shutil.make_archive(zip_path.replace(".zip", ""), 'zip', imagenes_dir)
        st.download_button("Descargar imágenes tácticas", data=open(zip_path, "rb").read(), file_name="imagenes_fen.zip")
