from server import app

from modules.authentication.types import AccessTokenErrorCode
from modules.comment.types import CommentErrorCode
from tests.modules.comment.base_test_comment import BaseTestComment


class TestCommentApi(BaseTestComment):

    def test_create_comment_success(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        comment_data = {"description": self.DEFAULT_COMMENT_DESCRIPTION}

        response = self.make_authenticated_request("POST", account.id, task.id, token, data=comment_data)

        assert response.status_code == 201
        assert response.json is not None
        self.assert_comment_response(
            response.json, description=self.DEFAULT_COMMENT_DESCRIPTION, account_id=account.id, task_id=task.id
        )

    def test_create_comment_missing_description(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        comment_data = {"some_key": "some_value"}

        response = self.make_authenticated_request("POST", account.id, task.id, token, data=comment_data)

        self.assert_error_response(response, 400, CommentErrorCode.BAD_REQUEST)
        assert "Description is required" in response.json.get("message")

    def test_create_comment_empty_body(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        comment_data = {}

        response = self.make_authenticated_request("POST", account.id, task.id, token, data=comment_data)

        self.assert_error_response(response, 400, CommentErrorCode.BAD_REQUEST)
        assert "Description is required" in response.json.get("message")

    def test_create_comment_no_auth(self) -> None:
        account, _ = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        comment_data = {"description": self.DEFAULT_COMMENT_DESCRIPTION}

        response = self.make_unauthenticated_request("POST", account.id, task.id, data=comment_data)

        self.assert_error_response(response, 401, AccessTokenErrorCode.AUTHORIZATION_HEADER_NOT_FOUND)

    def test_create_comment_invalid_token(self) -> None:
        account, _ = self.create_account_and_get_token()
        invalid_token = "invalid_token"
        task = self.create_test_task(account.id)
        comment_data = {"description": self.DEFAULT_COMMENT_DESCRIPTION}

        response = self.make_authenticated_request("POST", account.id, task.id, invalid_token, data=comment_data)

        self.assert_error_response(response, 401, AccessTokenErrorCode.ACCESS_TOKEN_INVALID)

    def test_get_all_comments_empty(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)

        response = self.make_authenticated_request("GET", account.id, task.id, token)

        assert response.status_code == 200
        self.assert_pagination_response(response.json, expected_items_count=0, expected_total_count=0)

    def test_get_all_comments_with_comments(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        self.create_multiple_test_comments(account_id=account.id, task_id=task.id, count=3)

        response = self.make_authenticated_request("GET", account.id, task.id, token)

        assert response.status_code == 200
        self.assert_pagination_response(response.json, expected_items_count=3, expected_total_count=3)

        assert response.json["items"][0]["description"] == "Description 3"
        assert response.json["items"][1]["description"] == "Description 2"
        assert response.json["items"][2]["description"] == "Description 1"

    def test_get_all_comments_with_pagination(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        self.create_multiple_test_comments(account_id=account.id, task_id=task.id, count=5)

        response1 = self.make_authenticated_request("GET", account.id, task.id, token, query_params="page=1&size=2")
        response2 = self.make_authenticated_request("GET", account.id, task.id, token, query_params="page=2&size=2")

        assert response1.status_code == 200
        self.assert_pagination_response(
            response1.json, expected_items_count=2, expected_total_count=5, expected_page=1, expected_size=2
        )

        assert response2.status_code == 200
        self.assert_pagination_response(
            response2.json, expected_items_count=2, expected_total_count=5, expected_page=2, expected_size=2
        )

        assert response1.json["items"][0]["id"] != response2.json["items"][0]["id"]

    def test_get_all_comments_no_auth(self) -> None:
        account, _ = self.create_account_and_get_token()
        task = self.create_test_task(account.id)

        response = self.make_unauthenticated_request("GET", account.id, task.id)

        self.assert_error_response(response, 401, AccessTokenErrorCode.AUTHORIZATION_HEADER_NOT_FOUND)

    def test_get_specific_comment_success(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        created_comment = self.create_test_comment(account_id=account.id, task_id=task.id)

        response = self.make_authenticated_request("GET", account.id, task.id, token, comment_id=created_comment.id)

        assert response.status_code == 200
        self.assert_comment_response(response.json, expected_comment=created_comment)

    def test_get_specific_comment_not_found(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        non_existent_comment_id = "507f1f77bcf86cd799439011"

        response = self.make_authenticated_request(
            "GET", account.id, task.id, token, comment_id=non_existent_comment_id
        )

        self.assert_error_response(response, 404, CommentErrorCode.NOT_FOUND)

    def test_get_specific_comment_no_auth(self) -> None:
        account, _ = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        fake_comment_id = "507f1f77bcf86cd799439011"

        response = self.make_unauthenticated_request("GET", account.id, task.id, comment_id=fake_comment_id)

        self.assert_error_response(response, 401, AccessTokenErrorCode.AUTHORIZATION_HEADER_NOT_FOUND)

    def test_update_comment_success(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        created_comment = self.create_test_comment(
            account_id=account.id, task_id=task.id, description="Original Description"
        )
        update_data = {"description": "Updated Description"}

        response = self.make_authenticated_request(
            "PATCH", account.id, task.id, token, comment_id=created_comment.id, data=update_data
        )

        assert response.status_code == 200
        self.assert_comment_response(
            response.json,
            id=created_comment.id,
            account_id=account.id,
            task_id=task.id,
            description="Updated Description",
        )

    def test_update_comment_missing_description(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        created_comment = self.create_test_comment(account_id=account.id, task_id=task.id)
        update_data = {"some_key": "some_value"}

        response = self.make_authenticated_request(
            "PATCH", account.id, task.id, token, comment_id=created_comment.id, data=update_data
        )

        self.assert_error_response(response, 400, CommentErrorCode.BAD_REQUEST)
        assert "Description is required" in response.json.get("message")

    def test_update_comment_not_found(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        non_existent_comment_id = "507f1f77bcf86cd799439011"
        update_data = {"description": "Updated Description"}

        response = self.make_authenticated_request(
            "PATCH", account.id, task.id, token, comment_id=non_existent_comment_id, data=update_data
        )

        self.assert_error_response(response, 404, CommentErrorCode.NOT_FOUND)

    def test_update_comment_no_auth(self) -> None:
        account, _ = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        fake_comment_id = "507f1f77bcf86cd799439011"
        update_data = {"description": "Updated Description"}

        response = self.make_unauthenticated_request(
            "PATCH", account.id, task.id, comment_id=fake_comment_id, data=update_data
        )

        self.assert_error_response(response, 401, AccessTokenErrorCode.AUTHORIZATION_HEADER_NOT_FOUND)

    def test_delete_comment_success(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        created_comment = self.create_test_comment(
            account_id=account.id, task_id=task.id, description="This comment will be deleted"
        )

        delete_response = self.make_authenticated_request(
            "DELETE", account.id, task.id, token, comment_id=created_comment.id
        )

        assert delete_response.status_code == 204
        assert delete_response.data == b""

        get_response = self.make_authenticated_request("GET", account.id, task.id, token, comment_id=created_comment.id)
        assert get_response.status_code == 404

    def test_delete_comment_not_found(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        non_existent_comment_id = "507f1f77bcf86cd799439011"

        response = self.make_authenticated_request(
            "DELETE", account.id, task.id, token, comment_id=non_existent_comment_id
        )

        self.assert_error_response(response, 404, CommentErrorCode.NOT_FOUND)

    def test_delete_comment_no_auth(self) -> None:
        account, _ = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        fake_comment_id = "507f1f77bcf86cd799439011"

        response = self.make_unauthenticated_request("DELETE", account.id, task.id, comment_id=fake_comment_id)

        self.assert_error_response(response, 401, AccessTokenErrorCode.AUTHORIZATION_HEADER_NOT_FOUND)

    def test_comments_are_account_isolated_via_api(self) -> None:
        account1, token1 = self.create_account_and_get_token("user1@example.com", "password1")
        account2, token2 = self.create_account_and_get_token("user2@example.com", "password2")

        account1_task = self.create_test_task(account1.id)
        account1_comment = self.create_test_comment(account1.id, account1_task.id)

        get_response = self.make_cross_account_request(
            "GET", account1.id, account1_task.id, token2, comment_id=account1_comment.id
        )
        patch_response = self.make_cross_account_request(
            "PATCH",
            account1.id,
            account1_task.id,
            token2,
            comment_id=account1_comment.id,
            data={"description": "Hacked"},
        )
        delete_response = self.make_cross_account_request(
            "DELETE", account1.id, account1_task.id, token2, comment_id=account1_comment.id
        )

        self.assert_error_response(get_response, 401, AccessTokenErrorCode.ACCESS_TOKEN_INVALID)
        self.assert_error_response(patch_response, 401, AccessTokenErrorCode.ACCESS_TOKEN_INVALID)
        self.assert_error_response(delete_response, 401, AccessTokenErrorCode.ACCESS_TOKEN_INVALID)

        verify_response = self.make_authenticated_request(
            "GET", account1.id, account1_task.id, token1, comment_id=account1_comment.id
        )
        assert verify_response.status_code == 200
        assert verify_response.json.get("id") == account1_comment.id

    def test_comments_are_task_isolated_via_api(self) -> None:
        account, token = self.create_account_and_get_token()

        task1 = self.create_test_task(account.id)
        task2 = self.create_test_task(account.id)
        task1_comment = self.create_test_comment(account.id, task1.id)
        task2_comment = self.create_test_comment(account.id, task2.id)

        get_response = self.make_authenticated_request("GET", account.id, task1.id, token, comment_id=task2_comment.id)
        patch_response = self.make_authenticated_request(
            "PATCH", account.id, task1.id, token, comment_id=task2_comment.id, data={"description": "Hacked"}
        )
        delete_response = self.make_authenticated_request(
            "DELETE", account.id, task1.id, token, comment_id=task2_comment.id
        )

        self.assert_error_response(get_response, 404, CommentErrorCode.NOT_FOUND)
        self.assert_error_response(patch_response, 404, CommentErrorCode.NOT_FOUND)
        self.assert_error_response(delete_response, 404, CommentErrorCode.NOT_FOUND)

        verify_response = self.make_authenticated_request(
            "GET", account.id, task1.id, token, comment_id=task1_comment.id
        )
        assert verify_response.status_code == 200
        assert verify_response.json.get("id") == task1_comment.id

    def test_invalid_json_request_body(self) -> None:
        account, token = self.create_account_and_get_token()
        task = self.create_test_task(account.id)
        invalid_json_data = "invalid json"

        with app.test_client() as client:
            response = client.post(
                self.get_comment_api_url(account.id, task.id),
                headers={**self.HEADERS, "Authorization": f"Bearer {token}"},
                data=invalid_json_data,
            )

        assert response.status_code == 400
