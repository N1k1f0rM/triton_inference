import json
import os

import httpx
import streamlit as st
from PIL import Image

st.set_page_config(page_title="AI Multimodal Interface", layout="wide")
st.title("AI Multimodal Interface")

BACKEND_URL = os.getenv("BACKEND_URL", "http://app:8081")

VISION_ENDPOINT = f"{BACKEND_URL}/v2/models/mobilenet-v3-large/vision"
CHAT_ENDPOINT = f"{BACKEND_URL}/v2/models/qwen2.5-1.5b/chat"
LOGIN_ENDPOINT = f"{BACKEND_URL}/auth/login"
REGISTER_ENDPOINT = f"{BACKEND_URL}/auth/register"


if "access_token" not in st.session_state:
    st.session_state.access_token = None


def login_form():
    st.subheader("Вход в систему")
    with st.form("login_form"):
        username = st.text_input("Email (username)")
        password = st.text_input("Пароль", type="password")
        submitted = st.form_submit_button("Войти")

        if submitted:
            data = {"username": username, "password": password}
            try:
                response = httpx.post(LOGIN_ENDPOINT, data=data)
                response.raise_for_status()
                tokens = response.json()
                st.session_state.access_token = tokens["access_token"]
                st.success("Успешный вход!")
                st.rerun()
            except httpx.HTTPStatusError as e:
                st.error(
                    f"Ошибка входа: {e.response.status_code} - Неверный логин или пароль"
                )
            except httpx.RequestError as e:
                st.error(f"Ошибка сети: {e}")


def register_form():
    st.subheader("Регистрация")
    with st.form("register_form"):
        email = st.text_input("Email")
        password = st.text_input("Пароль", type="password")
        submitted = st.form_submit_button("Создать аккаунт")

        if not submitted:
            return

        try:
            created = httpx.post(
                REGISTER_ENDPOINT,
                json={"email": email, "password": password},
                timeout=30,
            )
            if created.status_code == 400:
                st.error("Такой email уже зарегистрирован. Войдите.")
                return
            created.raise_for_status()

            logged_in = httpx.post(
                LOGIN_ENDPOINT,
                data={"username": email, "password": password},
                timeout=30,
            )
            logged_in.raise_for_status()
            st.session_state.access_token = logged_in.json()["access_token"]
            st.rerun()
        except httpx.HTTPStatusError as e:
            st.error(f"Не удалось зарегистрироваться: {e.response.status_code}")
        except httpx.RequestError as e:
            st.error(f"Ошибка сети: {e}")


if not st.session_state.access_token:
    login_tab, register_tab = st.tabs(["Вход", "Регистрация"])
    with login_tab:
        login_form()
    with register_tab:
        register_form()
    st.stop()

with st.sidebar:
    if st.button("Выйти"):
        st.session_state.access_token = None
        st.session_state.messages = []
        st.rerun()

headers = {"Authorization": f"Bearer {st.session_state.access_token}"}


tab1, tab2 = st.tabs(["Классификация изображений", "Чат с LLM"])

with tab1:
    st.header("Классификация изображений")
    uploaded_file = st.file_uploader(
        "Выберите изображение...", type=["jpg", "jpeg", "png"]
    )

    if uploaded_file is not None:
        image = Image.open(uploaded_file)

        st.image(image, caption="Загруженное изображение", width="stretch")

        if st.button("Классифицировать"):
            with st.spinner("Отправка в Triton..."):
                files = {
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        uploaded_file.type,
                    )
                }
                try:
                    with httpx.Client(timeout=30.0) as client:
                        response = client.post(
                            VISION_ENDPOINT, files=files, headers=headers
                        )
                        response.raise_for_status()

                        data = response.json()
                        st.subheader("Результаты (Топ-5):")

                        for pred in data.get("predictions", []):
                            label = pred["label"].replace("_", " ").capitalize()
                            score = pred["score"] * 100

                            st.markdown(f"**{label}** — `{score:.2f}%`")

                except httpx.HTTPStatusError as e:
                    if e.response.status_code == 401:
                        st.error("Сессия истекла. Войдите заново.")
                        st.session_state.access_token = None
                        st.rerun()
                    else:
                        st.error(
                            f"HTTP Error: {e.response.status_code} - {e.response.text}"
                        )
                except httpx.RequestError as e:
                    st.error(f"Request Error: {e}")

with tab2:
    st.header("Чат с LLM")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ваш вопрос..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        api_payload = {"messages": st.session_state.messages, "stream": True}

        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""

            try:
                with httpx.Client(timeout=None) as client:
                    with client.stream(
                        "POST", CHAT_ENDPOINT, json=api_payload, headers=headers
                    ) as response:
                        if response.status_code == 401:
                            st.error("Сессия истекла. Войдите заново.")
                            st.session_state.access_token = None
                            st.rerun()

                        response.raise_for_status()

                        for line in response.iter_lines():
                            if line:
                                if line.startswith("data: "):
                                    data_str = line[6:]

                                    if data_str == "[DONE]":
                                        break

                                    try:
                                        chunk = json.loads(data_str)
                                        if chunk.get("error"):
                                            full_response = str(chunk["error"])
                                            message_placeholder.markdown(full_response)
                                            break
                                        token = chunk.get("text_output", "")
                                        if token:
                                            full_response += token
                                            message_placeholder.markdown(
                                                full_response + "▌"
                                            )
                                    except json.JSONDecodeError:
                                        pass
            except httpx.RequestError as e:
                st.error(f"Ошибка сети: {e}")
                full_response = "Ошибка при получении ответа."

            message_placeholder.markdown(full_response)
            st.session_state.messages.append(
                {"role": "assistant", "content": full_response}
            )
