
import psycopg2


# ==================== ПОДКЛЮЧЕНИЕ К БАЗЕ ====================

def connect_db():
    """Подключиться к базе данных"""
    try:
        conn = psycopg2.connect(
            database="clients_db",
            user="vlada",  # если не работает, попробуйте "vlada"
            password="1488",  # ваш пароль, если есть
            host="localhost",
            port="5432"
        )
        return conn
    except Exception as e:
        print(f"Ошибка подключения: {e}")
        return None


# ==================== ОСНОВНЫЕ ФУНКЦИИ ====================

def create_tables(conn):
    """1. Создать таблицы в базе данных"""
    cursor = conn.cursor()

    # Таблица клиентов
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id SERIAL PRIMARY KEY,
            first_name VARCHAR(50) NOT NULL,
            last_name VARCHAR(50) NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL
        )
    """)

    # Таблица телефонов
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS phones (
            id SERIAL PRIMARY KEY,
            client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
            phone VARCHAR(20) NOT NULL
        )
    """)

    conn.commit()
    cursor.close()
    print("✅ Таблицы созданы")
    return True


def add_client(conn, first_name, last_name, email, phones=None):
    """2. Добавить нового клиента"""
    cursor = conn.cursor()

    try:
        # Добавляем клиента
        cursor.execute(
            "INSERT INTO clients (first_name, last_name, email) VALUES (%s, %s, %s) RETURNING id",
            (first_name, last_name, email)
        )
        client_id = cursor.fetchone()[0]

        # Добавляем телефоны, если они есть
        if phones:
            for phone in phones:
                cursor.execute(
                    "INSERT INTO phones (client_id, phone) VALUES (%s, %s)",
                    (client_id, phone)
                )

        conn.commit()
        print(f"✅ Клиент {first_name} {last_name} добавлен. ID: {client_id}")
        return client_id

    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка: {e}")
        return None
    finally:
        cursor.close()


def add_phone(conn, client_id, phone):
    """3. Добавить телефон для клиента"""
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO phones (client_id, phone) VALUES (%s, %s)",
            (client_id, phone)
        )
        conn.commit()
        print(f"✅ Телефон {phone} добавлен клиенту ID {client_id}")
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка: {e}")
        return False
    finally:
        cursor.close()


def update_client(conn, client_id, first_name=None, last_name=None, email=None):
    """4. Изменить данные клиента"""
    cursor = conn.cursor()

    updates = []
    values = []

    if first_name:
        updates.append("first_name = %s")
        values.append(first_name)
    if last_name:
        updates.append("last_name = %s")
        values.append(last_name)
    if email:
        updates.append("email = %s")
        values.append(email)

    if not updates:
        print("⚠️ Нечего обновлять")
        return False

    values.append(client_id)
    query = f"UPDATE clients SET {', '.join(updates)} WHERE id = %s"

    try:
        cursor.execute(query, values)
        conn.commit()
        print(f"✅ Данные клиента ID {client_id} обновлены")
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка: {e}")
        return False
    finally:
        cursor.close()


def delete_phone(conn, client_id, phone):
    """5. Удалить телефон клиента"""
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM phones WHERE client_id = %s AND phone = %s",
            (client_id, phone)
        )
        conn.commit()
        print(f"✅ Телефон {phone} удален у клиента ID {client_id}")
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка: {e}")
        return False
    finally:
        cursor.close()


def delete_client(conn, client_id):
    """6. Удалить клиента"""
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM clients WHERE id = %s", (client_id,))
        conn.commit()
        print(f"✅ Клиент ID {client_id} удален")
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка: {e}")
        return False
    finally:
        cursor.close()


def find_client(conn, search_term):
    """7. Найти клиента"""
    cursor = conn.cursor()

    try:
        # Ищем по имени, фамилии, email
        cursor.execute("""
            SELECT c.id, c.first_name, c.last_name, c.email, 
                   array_agg(p.phone) as phones
            FROM clients c
            LEFT JOIN phones p ON c.id = p.client_id
            WHERE c.first_name ILIKE %s 
               OR c.last_name ILIKE %s 
               OR c.email ILIKE %s
            GROUP BY c.id
        """, (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%'))

        clients = cursor.fetchall()

        # Если не нашли, ищем по телефону
        if not clients:
            cursor.execute("""
                SELECT DISTINCT c.id, c.first_name, c.last_name, c.email,
                       array_agg(p.phone) as phones
                FROM clients c
                JOIN phones p ON c.id = p.client_id
                WHERE p.phone ILIKE %s
                GROUP BY c.id
            """, (f'%{search_term}%',))
            clients = cursor.fetchall()

        return clients

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return []
    finally:
        cursor.close()


# ==================== ДЕМОНСТРАЦИЯ РАБОТЫ ====================

def main():
    """Демонстрация работы всех функций"""
    print("=" * 50)
    print("ДЕМОНСТРАЦИЯ РАБОТЫ ПРОГРАММЫ")
    print("=" * 50)

    # Подключаемся к базе
    print("\n1. Подключаемся к базе данных...")
    conn = connect_db()
    if not conn:
        print("❌ Не удалось подключиться")
        return

    # Создаем таблицы
    print("\n2. Создаем таблицы...")
    create_tables(conn)

    # Добавляем клиентов
    print("\n3. Добавляем клиентов...")

    # Клиент с двумя телефонами
    client1_id = add_client(
        conn,
        "Иван",
        "Иванов",
        "ivan@mail.ru",
        ["8-999-123-45-67", "8-495-111-22-33"]
    )

    # Клиент с одним телефоном
    client2_id = add_client(
        conn,
        "Мария",
        "Петрова",
        "maria@mail.ru",
        ["8-916-555-44-33"]
    )

    # Клиент без телефона
    client3_id = add_client(
        conn,
        "Алексей",
        "Сидоров",
        "alex@mail.ru"
    )

    # Добавляем телефон
    print("\n4. Добавляем телефон клиенту...")
    if client1_id:
        add_phone(conn, client1_id, "8-800-100-20-30")

    # Изменяем данные
    print("\n5. Изменяем данные клиента...")
    if client2_id:
        update_client(conn, client2_id, email="maria.new@mail.ru")

    # Удаляем телефон
    print("\n6. Удаляем телефон...")
    if client1_id:
        delete_phone(conn, client1_id, "8-495-111-22-33")

    # Поиск клиентов
    print("\n7. Ищем клиентов...")

    print("По имени 'Иван':")
    clients = find_client(conn, "Иван")
    for client in clients:
        phones = ', '.join(client[4]) if client[4] else 'нет телефона'
        print(f"  - {client[1]} {client[2]}, email: {client[3]}, телефоны: {phones}")

    print("\nПо телефону '916':")
    clients = find_client(conn, "916")
    for client in clients:
        phones = ', '.join(client[4]) if client[4] else 'нет телефона'
        print(f"  - {client[1]} {client[2]}, email: {client[3]}, телефоны: {phones}")

    # Удаляем клиента
    print("\n8. Удаляем клиента...")
    if client3_id:
        delete_client(conn, client3_id)

    # Закрываем соединение
    conn.close()
    print("\n" + "=" * 50)
    print("✅ Демонстрация завершена успешно!")
    print("=" * 50)


# Запуск программы
if __name__ == "__main__":
    main()