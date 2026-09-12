from typing import Literal
import logging
from contextlib import asynccontextmanager
from datetime import datetime

import aiomysql
import asyncio

from src.settings import get_settings

logger = logging.getLogger(__name__)

_connection_pool = None


async def _safe_rollback(conn, source: str = "unknown") -> None:
    """Rollback only when possible; never mask the original exception."""
    if not conn or getattr(conn, "closed", True):
        return
    try:
        await conn.rollback()
    except aiomysql.Error as rollback_error:
        logger.warning(f"[DB] Rollback skipped ({source}): {rollback_error}")


async def init_db_pool():
    global _connection_pool
    settings = get_settings()
    POOL_SIZE = 16
    if _connection_pool is None:
        _connection_pool = await aiomysql.create_pool(minsize=1, maxsize=POOL_SIZE, **settings.db_config)
        logger.info("Database pool created")
    return _connection_pool


async def get_connection_from_pool():
    """
    Context manager that safely checks out a connection from the pool,
    and returns it afterward (even if errors happen).
    Automatically rebuilds the pool if it breaks.
    """
    global _connection_pool
    conn = None
    if _connection_pool is None:
        raise RuntimeError("Database pool is not initialized")

    try:
        conn = await _connection_pool.acquire()
        await conn.ping(reconnect=True)
        logger.debug("[DB] Got connection from pool: id=%s", id(conn))
    except Exception as e:
        logger.warning(f"[DB CONNECTION] Failed to get healthy pooled connection: {e}")
        if conn:
            conn.close()
            _connection_pool.release(conn)
        raise
    return conn


@asynccontextmanager
async def get_db_connection():
    """
    Context manager for safely acquiring and releasing a DB connection.
    Rolls back on error when possible and always releases the connection.
    """
    conn = None
    try:
        conn = await get_connection_from_pool()
        # Test connection quickly (cheap ping)
        # conn.ping(reconnect=True, attempts=1, delay=0)

        yield conn  # hand off to the calling code

    except aiomysql.Error as e:
        await _safe_rollback(conn, source="get_db_connection")
        logger.error("[DB ERROR] %s", e)
        raise  # propagate error up to cog

    finally:
        if conn:
            _connection_pool.release(conn)  # release_connection(conn)


async def execute_query(conn, query, params=None, fetch="all", isProc: bool = False):
    """
    Safely executes an SQL query with rollback on error.
    :conn: DB connection object
    :query: SQL query string
    :params: Optional tuple/list of parameters
    :fetch: "all", "one", or None (for INSERT/UPDATE/DELETE)
    :return: Query result or None if no result
    """
    async with conn.cursor(aiomysql.DictCursor) as cursor:
        try:
            if isProc:
                await cursor.callproc(query, params or ())
            else:
                await cursor.execute(query, params or ())

            if fetch == "all":
                result = await cursor.fetchall()
            elif fetch == "one":
                result = await cursor.fetchone()
            else:
                result = None

            await conn.commit()
            return result

        except Exception as e:
            await _safe_rollback(conn, source="execute_query")
            logger.error(f"[DB QUERY ERROR]: {e}\nQuery: {query}\nParams: {params}")
            raise


async def get_machines(db):
    sql_getmachines = "SELECT CAST(id AS CHAR) AS id, CAST(name AS CHAR) AS name FROM machines;"
    machines_dict = await execute_query(db, sql_getmachines)
    return machines_dict


###################################################################
# Database calls for event registration
###################################################################

async def get_registration_events(db) -> list[dict] | None:
    """ Gets event information from database.
    """
    sql_getregevents = ("""SELECT id AS scheduled_event_id,
                            event_id AS event_id,
                            CAST(display_name AS CHAR) AS event_name,
                            utc_start_dt AS start_time,
                            utc_end_dt AS end_time,
                            CAST(mode AS CHAR) AS mode,
                            CAST(scoring_method AS CHAR) AS scoring,
                            CAST(is_machine_input_required AS SIGNED) AS machine_required
                        FROM events_scheduled 
                        WHERE is_registration_event = 1 
                            AND utc_end_dt > CURRENT_TIMESTAMP;
                        """
                       )
    reg_event_dict = await execute_query(db, sql_getregevents, params=None, fetch="all", isProc=False)
    if reg_event_dict:
        return reg_event_dict
    else:
        return None


async def get_event_description(db, event_id: int) -> str | None:
    """ Gets event information from database.
    """
    sql_getevent = """
                    SELECT description
                    FROM events
                    WHERE id = %s
                    """
    params = (event_id,)
    event_desc = await execute_query(db, sql_getevent, params=params, fetch="one", isProc=False)
    if event_desc:
        return event_desc["description"]
    else:
        return None
    

async def get_registration_period(db, scheduled_event_id: int) -> dict | None:
    """
    """
    sql_get_regperiod = """
                    SELECT id AS reg_period_id,
                            registration_open AS reg_open,
                            registration_close AS reg_close,
                            manual_override AS manual_override
                    FROM registration_period
                    WHERE scheduled_event_id = %s
                    """
    params = (scheduled_event_id,)
    reginfo = await execute_query(db, sql_get_regperiod, params=params, fetch="one", isProc=False)
    return reginfo


async def get_event_divisions(db, event_id) -> list[dict] | None:
    sql_geteventdivisions = ("""SELECT A.id AS id, 
                                CAST(A.name AS CHAR) AS name,
                                CAST(A.alt_name AS CHAR) AS alt_name,
                                A.capacity AS capacity, 
                                (SELECT COUNT(*)
                                    FROM user_divisions
                                    WHERE user_divisions.division_id = A.id) AS num_registered,
                                CAST(A.emote AS CHAR) AS emote
                                FROM divisions A
                                INNER JOIN events_scheduled B
                                    ON B.id = A.scheduled_event_id
                                WHERE A.scheduled_event_id = %s"""
                             )
    divisions_dict = await execute_query(db, sql_geteventdivisions, params=(str(event_id),))
    # Recast numbers as numbers
    if divisions_dict:
        return divisions_dict
    else:
        return None


async def get_event_teams(db, event_id):
    sql_geteventteams = ("""SELECT A.id AS id, 
                         CAST(A.name AS CHAR) AS name,
                         CAST(A.alt_name AS CHAR) AS alt_name,
                         A.capacity AS capacity,
                         (SELECT COUNT(*)
                            FROM user_teams
                            WHERE user_teams.team_id = A.id) AS num_registered,
                         CAST(A.emote AS CHAR) AS emote
                         FROM teams A
                         INNER JOIN events_scheduled B
                         ON B.id = A.scheduled_event_id
                         WHERE A.scheduled_event_id = %s"""
                         )
    teams_dict = await execute_query(db, sql_geteventteams, params=(str(event_id),))
    # Recast numbers as numbers
    if teams_dict:
        return teams_dict
    else:
        return None


async def create_update_event(db,
                              id: int | None,
                              name: str,
                              description: str | None,
                              duration: int | None,
                              mode: Literal["99","classic"],
                              scoring: Literal["points","placement"],
                              ) -> int | None:
    """ Adds/Updates entry to/in events table.
        Non-parameter arguments:
        - game_id = 1
    """
    if id:
        # Entry exists -- update
        sql_update_event = """UPDATE events
                                SET
                                    name = IFNULL(%s, name),
                                    description = IFNULL(%s, description),
                                    hour_duration = IFNULL(%s, hour_duration),
                                    mode = %s,
                                    scoring_method = %s
                                WHERE id = %s
                            """
        params = (name, description, duration, mode, scoring, id,)
        await execute_query(db, sql_update_event, params=params, fetch=None, isProc=False)
        return id
    else:
        # Entry does not exist -- create new
        sql_new_event = """INSERT INTO events
                            (game_id, name, description, hour_duration, mode, scoring_method)
                            VALUES 
                            (1, %s, %s, %s, %s, %s)
                            ON DUPLICATE KEY UPDATE
                                name = VALUES(name),
                                description = VALUES(description),
                                hour_duration = VALUES(hour_duration),
                                mode = VALUES(mode),
                                scoring_method = VALUES(scoring_method)
                        """
        params = (name, description, duration, mode, scoring,)
        await execute_query(db, sql_new_event, params=params, fetch=None, isProc=False)
        sql_fetch_id = "SELECT LAST_INSERT_ID() AS id"
        event_id = await execute_query(db, sql_fetch_id, params=None, fetch="one", isProc=False)
        return event_id["id"]


async def create_update_scheduled_event(db, 
                                        id: int | None,
                                        event_id: int,
                                        name: str,
                                        start_time: datetime,
                                        end_time: datetime,
                                        mode: Literal["99","classic"],
                                        scoring: Literal["points","placement"],
                                        machine_required: bool
                                        ):
    """ Adds/Updates entry to/in events table.
        Non-parameter arguments:
        - is_registration_event = 1
    """
    match machine_required:
        case True:
            machine_required_int = 1
        case False:
            machine_required_int = 0
    if id:
        # Entry exists -- update
        sql_update_scheduled_event = """UPDATE events_scheduled
                                        SET
                                            event_id = CAST(IFNULL(%s, event_id) AS SIGNED),
                                            display_name = IFNULL(%s, display_name),
                                            utc_start_dt = IFNULL(%s, utc_start_dt),
                                            utc_end_dt = IFNULL(%s, utc_end_dt),
                                            mode = CAST(%s AS CHAR),
                                            scoring_method = %s,
                                            is_registration_event = 1,
                                            is_machine_input_required = IFNULL(%s, is_machine_input_required)
                                        WHERE id = %s
                                    """
        params = (event_id, name, 
                  start_time.strftime("%Y-%m-%d %H:%M:%S") if start_time is not None else None, 
                  end_time.strftime("%Y-%m-%d %H:%M:%S") if end_time is not None else None,
                  mode, scoring, 
                  machine_required,
                  id,)
        await execute_query(db, sql_update_scheduled_event, params=params, fetch=None, isProc=False)
        return id
    else:
        # Entry does not exist -- create new
        sql_new_scheduled_event = """INSERT INTO events_scheduled
                                    (event_id, display_name, utc_start_dt, 
                                        utc_end_dt, mode, scoring_method,
                                        is_registration_event, is_machine_input_required
                                        )
                                    VALUES 
                                    (%s, %s, %s, %s, %s, %s, 1, %s)
                                    ON DUPLICATE KEY UPDATE
                                        utc_start_dt = VALUES(utc_start_dt),
                                        utc_end_dt = VALUES(utc_end_dt),
                                        mode = VALUES(mode),
                                        scoring_method = VALUES(scoring_method),
                                        is_registration_event = VALUES(is_registration_event),
                                        is_machine_input_required = VALUES(is_machine_input_required);
                                """
        params = (int(event_id), name, 
                  start_time.strftime("%Y-%m-%d %H:%M:%S") if start_time is not None else None, 
                  end_time.strftime("%Y-%m-%d %H:%M:%S") if end_time is not None else None, 
                  #"2026-09-01 01:00", "2026-09-01 03:00",
                  mode, scoring, machine_required_int,
                  )
        #
        await execute_query(db, sql_new_scheduled_event, 
                            params=params, fetch=None, isProc=False)
        sql_fetch_id = "SELECT LAST_INSERT_ID() AS id"
        scheduled_event_id = await execute_query(db, sql_fetch_id, params=None, fetch="one", isProc=False)
        return scheduled_event_id["id"]


async def create_update_divteam(db, 
                                id: int | None,
                                scheduled_event_id: int, 
                                div_team: Literal["divisions","teams"],
                                name: str,
                                alt_name: str | None,
                                emote: str | None,
                                capacity: int | None,
                                ):
    """ Adds/Updates entry to/in either divisions or teams table,
        depending on input argument div_team.
    """
    if id:
        # Entry exists -- update
        sql_update_divteam = f"""UPDATE {div_team}
                                SET
                                    scheduled_event_id = IFNULL(%s, scheduled_event_id),
                                    name = IFNULL(%s, name),
                                    alt_name = IFNULL(%s, alt_name),
                                    emote = IFNULL(%s, emote),
                                    capacity = IFNULL(%s, capacity)
                                WHERE id = %s
                            """
        params = (scheduled_event_id, name, alt_name, emote, capacity, id,)
        await execute_query(db, sql_update_divteam, params=params, fetch=None, isProc=False)
        return id
    else:
        # Entry does not exist -- create new
        sql_new_divteam = f"""INSERT INTO {div_team}
                            (scheduled_event_id, name, alt_name, emote, capacity)
                            VALUES 
                            (%s, %s, %s, %s, %s)
                        """
        params = (scheduled_event_id, name, alt_name, emote, capacity,)
        await execute_query(db, sql_new_divteam, 
                            params=params, fetch=None, isProc=False)
        sql_fetch_id = "SELECT LAST_INSERT_ID() AS id"
        div_team_id = await execute_query(db, sql_fetch_id, params=None, fetch="one", isProc=False)
        return div_team_id["id"]


async def create_update_registration_period(db,
                                     id: int | None,
                                     scheduled_event_id: int,
                                     reg_open: datetime | None,
                                     reg_close: datetime | None
                                     ):
    """ Enters registration period information into the database.
    """
    if id:
        # Entry exists -- update
        sql_update_reg_period = """UPDATE registration_period
                                    SET
                                        scheduled_event_id = IFNULL(%s, scheduled_event_id),
                                        registration_open = IFNULL(%s, registration_open),
                                        registration_close = IFNULL(%s, registration_close)
                                    WHERE id = %s
                                """
        params = (scheduled_event_id, 
                  reg_open.strftime("%Y-%m-%d %H:%M:%S") if reg_open is not None else None, 
                  reg_close.strftime("%Y-%m-%d %H:%M:%S") if reg_close is not None else None, 
                  id,)
        await execute_query(db, sql_update_reg_period, params=params, fetch=None, isProc=False)
        return id
    else:
        # Entry does not exist -- create new
        sql_new_reg_period = """INSERT INTO registration_period
                                (scheduled_event_id, registration_open, registration_close)
                                VALUES 
                                (%s, %s, %s);
                            """
        params = (scheduled_event_id, 
                  reg_open.strftime("%Y-%m-%d %H:%M:%S") if reg_open is not None else None, 
                  reg_close.strftime("%Y-%m-%d %H:%M:%S") if reg_close is not None else None
                  ,)
        await execute_query(db, sql_new_reg_period, 
                                       params=params, fetch=None, isProc=False)
        sql_fetch_id = "SELECT LAST_INSERT_ID() AS id"
        reg_period_id = await execute_query(db, sql_fetch_id, params=None, fetch="one", isProc=False)
        return reg_period_id["id"]

    
async def update_event_race_options(db, scheduled_event_id: int, race_json: str) -> int:
    """ On Duplicate SQL needed to preserve existing primary key and not auto-increment it
    """
    sql_update_race_options = """ INSERT INTO events_scheduled_config
                                        (scheduled_event_id, prix_options)
                                    VALUES (%s, %s)
                                    ON DUPLICATE KEY UPDATE 
                                        prix_options = %s;
                                """
    params = (scheduled_event_id, race_json, race_json,)
    await execute_query(db, sql_update_race_options, params=params, fetch=None, isProc=False)


async def get_private_prix_options(db) -> dict:
    """ Output dictionary format:
        - id (int)
        - name (str)
        - mode (str)
        - tickets (int)
    """
    sql_get_private_prix = """ SELECT
                                    g.id AS db_id,
                                    g.name AS name,
                                    g.mode AS mode,
                                    gp.tickets AS tickets
                                FROM grand_prix g
                                CROSS JOIN game_modes gp ON gp.short_name = 'GP'

                                UNION ALL

                                SELECT 
                                    m.id AS db_id,
                                    m.name AS name,
                                    m.mode AS mode,
                                    m.tickets AS tickets
                                FROM game_modes m
                                WHERE m.short_name IN ('99', 'Pro', 'TB', 'cMP', 'MP');
                            """
    prix_dict = await execute_query(db, sql_get_private_prix, params=None, fetch="all", isProc=False)

    return prix_dict


async def get_race_config_db(db, scheduled_event_id):
    """
    """
    sql_get_race_config = """   SELECT DISTINCT
                                    jt.race_id AS db_id,
                                    COALESCE(gm.name, gp.name) AS name
                                FROM events_scheduled_config esc
                                -- 1. Unpack all db_id values from the JSON array
                                CROSS JOIN JSON_TABLE(
                                    esc.prix_options,
                                    '$[*]' COLUMNS (
                                        race_id INT PATH '$.db_id'
                                    )
                                ) AS jt
                                -- 2. Try to match against game_mode
                                LEFT JOIN game_modes gm 
                                    ON gm.id = jt.race_id
                                -- 3. Try to match against grand_prix
                                LEFT JOIN grand_prix gp 
                                    ON gp.id = jt.race_id
                                WHERE esc.scheduled_event_id = %s -- Replace with your event filter
                                -- 4. Filter out any IDs that didn't match either table
                                AND (gm.id IS NOT NULL OR gp.id IS NOT NULL);
                            """
    params = (scheduled_event_id,)
    race_dict = await execute_query(db, sql_get_race_config, params=params, fetch="all", isProc=False)
    return race_dict


async def update_event_machines(db, 
        config_id: int, scheduled_event_id: int, machine_json: str) -> int:
    """ On Duplicate SQL needed to preserve existing primary key and not auto-increment it
    """
    sql_update_machines = """INSERT INTO events_scheduled_config
                            (id, scheduled_event_id, machine_options)
                            VALUES (%s, %s, %s)
                            ON DUPLICATE KEY UPDATE 
                            machine_options = %s;
                        """
    params = (config_id, scheduled_event_id, machine_json, machine_json,)
    await execute_query(db, sql_update_machines, params=params, fetch=None, isProc=False)

    sql_fetch_id = "SELECT LAST_INSERT_ID() AS id"
    config_db_id = await execute_query(db, sql_fetch_id, params=None, fetch="one", isProc=False)

    return config_db_id


async def get_machine_config_db(db, scheduled_event_id: int) -> tuple[int, dict]:
    """ Get config_id and json string of machine data from database.
    """
    sql_get_config_id = """ SELECT id AS config_id
                            FROM events_scheduled_config
                            WHERE scheduled_event_id = %s
                        """
    params = (scheduled_event_id,)
    config_dict = await execute_query(db, sql_get_config_id, params=params, fetch="one", isProc=False)

    sql_grab_machines = """ SELECT DISTINCT
                                m.id,
                                m.name
                            FROM events_scheduled_config esc
                            -- Extract 'db_id' from each object in the array
                            CROSS JOIN JSON_TABLE(
                                esc.machine_options,
                                '$[*]' COLUMNS (
                                    machine_id INT PATH '$.db_id'
                                )
                            ) AS jt
                            JOIN machines m 
                                ON m.id = jt.machine_id
                            WHERE esc.scheduled_event_id = %s;
                        """
    params = (scheduled_event_id,)
    m_dict = await execute_query(db, sql_grab_machines, params=params, fetch="all", isProc=False)

    if config_dict:
        return config_dict["config_id"], m_dict
    else:
        return None, m_dict
