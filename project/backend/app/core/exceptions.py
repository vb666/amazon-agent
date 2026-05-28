"""
自定义异常类 - 统一错误处理
"""


class AppException(Exception):
    """应用基础异常"""

    def __init__(self, message: str = "服务器内部错误", code: int = 500, status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppException):
    """资源未找到"""

    def __init__(self, resource: str = "资源", resource_id: str = ""):
        if resource_id:
            message = f"请求的{resource}（ID: {resource_id}）不存在"
        else:
            message = f"请求的{resource}不存在"
        super().__init__(message=message, code=404, status_code=404)


class ValidationError(AppException):
    """数据验证错误"""

    def __init__(self, message: str = "", errors: dict | list | None = None):
        self.errors = errors
        if not message:
            if errors:
                if isinstance(errors, dict):
                    details = "、".join(f"{field}: {msg}" for field, msg in errors.items())
                elif isinstance(errors, list):
                    details = "、".join(str(err) for err in errors)
                else:
                    details = str(errors)
                message = f"数据验证失败：{details}"
            else:
                message = "数据验证失败，请检查输入数据"
        super().__init__(message=message, code=422, status_code=422)


class AuthorizationError(AppException):
    """授权错误"""

    def __init__(self, message: str = "", required_role: str = ""):
        if not message:
            if required_role:
                message = f"权限不足，需要{required_role}角色"
            else:
                message = "权限不足，无法执行此操作"
        super().__init__(message=message, code=403, status_code=403)


class AuthenticationError(AppException):
    """认证错误"""

    def __init__(self, message: str = "登录已过期，请重新登录"):
        super().__init__(message=message, code=401, status_code=401)


class BusinessLogicError(AppException):
    """业务逻辑错误"""

    def __init__(self, message: str = "操作失败", code: int = 400):
        super().__init__(message=message, code=code, status_code=code)


class DuplicateError(AppException):
    """数据重复错误"""

    def __init__(self, resource: str = "数据", field: str = ""):
        if field:
            message = f"{resource}已存在（{field}重复）"
        else:
            message = f"{resource}已存在，不能重复添加"
        super().__init__(message=message, code=409, status_code=409)


class ExternalServiceError(AppException):
    """外部服务调用错误"""

    def __init__(self, service: str = "外部服务", message: str = ""):
        self.service = service
        if not message:
            message = f"外部服务调用失败：{service}，请稍后重试"
        super().__init__(message=message, code=502, status_code=502)
