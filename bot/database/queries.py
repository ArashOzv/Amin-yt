import datetime as dt
import hashlib
import logging
from database.session import Session
from database.session import CustomUser, SearchModel, VideoResult

from sqlalchemy.exc import SQLAlchemyError

from sqlalchemy import select, update

logger = logging.getLogger(__name__)

def db_register_user(username, first_name, last_name, bale_id):
    
    session = Session()

    try:
        user = CustomUser(
            username=username,
            first_name=first_name if first_name is not None else '',
            last_name=last_name if last_name is not None else '',
            bale_id=bale_id,
            email='',
            phone_number = '',
            date_joined=dt.datetime.now(),
            is_superuser=False,
            is_active=True,
            is_staff=False,
            password=hashlib.sha256(str(username).encode('utf-8')).hexdigest()
        )
        session.add(user)
        session.commit()

        return user
    except SQLAlchemyError as e:

        print(e)
        return None
    finally:
        session.close()


def db_get_user_by_id(user_id):
    """ user_id: can be bale_id, username or database id\n*return CustomUser object"""
    session = Session()


    try:
        user = session.query(CustomUser).filter(CustomUser.id == user_id).first()
        if not user:
            user = session.query(CustomUser).filter(CustomUser.username == user_id).first()
            if not user:
                user = session.query(CustomUser).filter(CustomUser.bale_id == user_id).first()
        return user

    except SQLAlchemyError as e:
        print(e)  # should log instead
        return None

    finally:
        session.close()



def db_get_search_input(search_hash, passed_session=None):
    """Return the SearchModel object for a given search_hash."""
    session = passed_session or Session()

    try:
        return session.query(SearchModel)\
            .filter(SearchModel.search_hash == search_hash)\
            .first()

    except SQLAlchemyError as e:
        logger.exception("Error fetching search input")
        return None

    finally:
        if not passed_session:
            session.close()


def db_get_video_results(search_hash, passed_session=None) -> list | None:
    """Return list of videos associated with a search_hash."""
    session = passed_session or Session()

    try:
        search_input = db_get_search_input(search_hash, session)

        if not search_input:
            return []

        return session.query(VideoResult)\
            .filter(VideoResult.search_id == search_input.id)\
            .all()

    except SQLAlchemyError as e:
        logger.exception("Error fetching video results")
        return []

    finally:
        if not passed_session:
            session.close()