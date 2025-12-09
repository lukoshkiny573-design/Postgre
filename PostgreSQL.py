import psycopg2

def create_db(conn):
    with conn.cursor() as cur:
        cur.execute("""
            DROP TABLE IF EXISTS client_phones;
            DROP TABLE IF EXISTS clients;
            
            CREATE TABLE clients (
                client_id SERIAL PRIMARY KEY,
                first_name VARCHAR(100) NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL
            );
            
            CREATE TABLE client_phones (
                phone_id SERIAL PRIMARY KEY,
                client_id INTEGER REFERENCES clients(client_id) ON DELETE CASCADE,
                phone VARCHAR(20) UNIQUE NOT NULL
            );
        """)
        conn.commit()

def add_client(conn, first_name, last_name, email, phones=None):
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO clients (first_name, last_name, email)
            VALUES (%s, %s, %s)
            RETURNING client_id;
        """, (first_name, last_name, email))
        client_id = cur.fetchone()[0]
        
        if phones:
            for phone in phones:
                cur.execute("""
                    INSERT INTO client_phones (client_id, phone)
                    VALUES (%s, %s);
                """, (client_id, phone))
        conn.commit()
    return client_id

def add_phone(conn, client_id, phone):
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO client_phones (client_id, phone)
            VALUES (%s, %s);
        """, (client_id, phone))
        conn.commit()

def change_client(conn, client_id, first_name=None, last_name=None, email=None, phones=None):
    with conn.cursor() as cur:
        if first_name:
            cur.execute("UPDATE clients SET first_name = %s WHERE client_id = %s", (first_name, client_id))
        if last_name:
            cur.execute("UPDATE clients SET last_name = %s WHERE client_id = %s", (last_name, client_id))
        if email:
            cur.execute("UPDATE clients SET email = %s WHERE client_id = %s", (email, client_id))
        
        if phones is not None:
            cur.execute("DELETE FROM client_phones WHERE client_id = %s", (client_id,))
            for phone in phones:
                cur.execute("INSERT INTO client_phones (client_id, phone) VALUES (%s, %s)", (client_id, phone))
        conn.commit()

def delete_phone(conn, client_id, phone):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM client_phones WHERE client_id = %s AND phone = %s", (client_id, phone))
        conn.commit()

def delete_client(conn, client_id):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM clients WHERE client_id = %s", (client_id,))
        conn.commit()

def find_client(conn, first_name=None, last_name=None, email=None, phone=None):
    with conn.cursor() as cur:
        query = """
            SELECT c.client_id, c.first_name, c.last_name, c.email, 
                   array_agg(cp.phone) AS phones
            FROM clients c
            LEFT JOIN client_phones cp ON c.client_id = cp.client_id
        """
        conditions = []
        params = []
        
        if first_name:
            conditions.append("c.first_name = %s")
            params.append(first_name)
        if last_name:
            conditions.append("c.last_name = %s")
            params.append(last_name)
        if email:
            conditions.append("c.email = %s")
            params.append(email)
        if phone:
            conditions.append("cp.phone = %s")
            params.append(phone)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " GROUP BY c.client_id, c.first_name, c.last_name, c.email"
        
        cur.execute(query, params)
        return cur.fetchall()

# Демонстрация работы функций
with psycopg2.connect(database="clients_db", user="postgres", password="postgres") as conn:
    # 1. Создание БД
    create_db(conn)
    
    # 2. Добавление клиентов
    client1_id = add_client(conn, "Иван", "Иванов", "ivan@example.com", ["+79991234567", "+79997654321"])
    client2_id = add_client(conn, "Пётр", "Петров", "petr@example.com")
    
    # 3. Добавление телефона
    add_phone(conn, client2_id, "+79991112233")
    
    # 4. Изменение данных клиента
    change_client(conn, client1_id, first_name="Иван", last_name="Иваныч", phones=["+79999999999"])
    
    # 5. Удаление телефона
    delete_phone(conn, client2_id, "+79991112233")
    
    # 6. Поиск клиента
    results = find_client(conn, first_name="Иван")
    for row in results:
        print(row)
    
    # 7. Удаление клиента
    delete_client(conn, client2_id)

conn.close()
