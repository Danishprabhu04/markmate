from fastapi import HTTPException, status


class UserAlreadyExists(HTTPException):
    """Exception raised when attempting to register a user with an existing email or username"""
    def __init__(self, detail: str = "User with this email or username already exists"):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail
        )


class UserNotFound(HTTPException):
    """Exception raised when a user is not found"""
    def __init__(self, detail: str = "User not found"):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail
        )


class ExamNotFound(HTTPException):
    """Exception raised when an exam is not found"""
    def __init__(self, detail: str = "Exam not found"):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail
        )


class EvaluationError(HTTPException):
    """Exception raised when evaluation fails"""
    def __init__(self, detail: str = "Evaluation failed"):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )


class InvalidToken(HTTPException):
    """Exception raised when token is invalid"""
    def __init__(self, detail: str = "Invalid token"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )


class PermissionDenied(HTTPException):
    """Exception raised when user doesn't have permission"""
    def __init__(self, detail: str = "Permission denied"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )
