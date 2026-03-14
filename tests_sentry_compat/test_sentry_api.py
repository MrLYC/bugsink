"""
Tests for Bugsink Sentry API Compatibility Layer

Tests the adapter layer using mocked models.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from bugsink_sentry_compat.adapters import (
    project_to_sentry,
    issue_to_sentry,
    _infer_level,
    _infer_status,
)
from bugsink_sentry_compat.auth import (
    get_auth_token_from_request,
)


# ============== Fixtures ==============

@pytest.fixture
def mock_project():
    """Create a mock Bugsink Project"""
    project = MagicMock()
    project.id = 1
    project.slug = "test-project"
    project.name = "Test Project"

    # Mock team
    team = MagicMock()
    team.id = 1
    team.slug = "test-team"
    team.name = "Test Team"
    project.team = team

    project.created_at = datetime(2024, 1, 1, tzinfo=timezone.utc)
    return project


@pytest.fixture
def mock_issue(mock_project):
    """Create a mock Bugsink Issue"""
    issue = MagicMock()
    issue.id = uuid.UUID("12345678-1234-1234-1234-123456789abc")
    issue.project = mock_project
    issue.calculated_type = "Exception"
    issue.calculated_value = "ValueError: something went wrong"
    issue.last_frame_function = "my_function"
    issue.first_seen = datetime(2024, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
    issue.last_seen = datetime(2024, 1, 2, 10, 0, 0, tzinfo=timezone.utc)
    issue.digested_event_count = 42
    issue.is_resolved = False
    issue.is_muted = False
    return issue


# ============== Adapter Tests ==============

class TestProjectAdapter:
    """Tests for project_to_sentry adapter"""

    def test_basic_conversion(self, mock_project):
        result = project_to_sentry(mock_project)

        assert result["id"] == "1"
        assert result["slug"] == "test-project"
        assert result["name"] == "Test Project"
        assert result["status"] == "active"
        assert result["platform"] == "other"

    def test_organization_included(self, mock_project):
        result = project_to_sentry(mock_project)

        org = result["organization"]
        assert org["id"] == "1"
        assert org["slug"] == "test-team"
        assert org["name"] == "Test Team"

    def test_no_team_defaults(self, mock_project):
        mock_project.team = None
        result = project_to_sentry(mock_project)

        org = result["organization"]
        assert org["id"] == "default"
        assert org["slug"] == "default"
        assert org["name"] == "Default Organization"


class TestIssueAdapter:
    """Tests for issue_to_sentry adapter"""

    def test_basic_conversion(self, mock_issue):
        result = issue_to_sentry(mock_issue)

        assert result["id"] == "12345678-1234-1234-1234-123456789abc"
        assert result["title"] == "ValueError: something went wrong"
        assert result["culprit"] == "my_function"
        assert result["count"] == 42

    def test_status_mapping(self, mock_issue):
        # unresolved
        mock_issue.is_resolved = False
        mock_issue.is_muted = False
        assert issue_to_sentry(mock_issue)["status"] == "unresolved"

        # resolved
        mock_issue.is_resolved = True
        mock_issue.is_muted = False
        assert issue_to_sentry(mock_issue)["status"] == "resolved"

        # ignored (muted)
        mock_issue.is_resolved = False
        mock_issue.is_muted = True
        assert issue_to_sentry(mock_issue)["status"] == "ignored"

    def test_level_inference(self, mock_issue):
        # error
        mock_issue.calculated_type = "Exception"
        mock_issue.calculated_value = "error occurred"
        assert issue_to_sentry(mock_issue)["level"] == "error"

        # warning - clear value first
        mock_issue.calculated_type = "Warning"
        mock_issue.calculated_value = "some warning"
        assert issue_to_sentry(mock_issue)["level"] == "warning"

        # info - clear value first
        mock_issue.calculated_type = "Info"
        mock_issue.calculated_value = "some info"
        assert issue_to_sentry(mock_issue)["level"] == "info"


class TestLevelInference:
    """Tests for _infer_level function"""

    def test_error_detection(self):
        issue = MagicMock(calculated_type="Exception", calculated_value="")
        assert _infer_level(issue) == "error"

    def test_warning_detection(self):
        issue = MagicMock(calculated_type="UserWarning", calculated_value="")
        assert _infer_level(issue) == "warning"

    def test_default_error(self):
        issue = MagicMock(calculated_type="Something", calculated_value="")
        assert _infer_level(issue) == "error"


class TestStatusInference:
    """Tests for _infer_status function"""

    def test_muted_takes_priority(self):
        issue = MagicMock(is_muted=True, is_resolved=True)
        # muted should take priority
        assert _infer_status(issue) == "ignored"

    def test_resolved(self):
        issue = MagicMock(is_muted=False, is_resolved=True)
        assert _infer_status(issue) == "resolved"

    def test_unresolved(self):
        issue = MagicMock(is_muted=False, is_resolved=False)
        assert _infer_status(issue) == "unresolved"


# ============== Auth Tests ==============

class TestAuthTokenExtraction:
    """Tests for get_auth_token_from_request"""

    def test_extracts_bearer_token(self):
        from django.test import RequestFactory
        factory = RequestFactory()
        request = factory.get('/api/0/projects/', HTTP_AUTHORIZATION='Bearer abc123')

        assert get_auth_token_from_request(request) == "abc123"

    def test_handles_missing_header(self):
        from django.test import RequestFactory
        factory = RequestFactory()
        request = factory.get('/api/0/projects/')

        assert get_auth_token_from_request(request) is None

    def test_handles_non_bearer(self):
        from django.test import RequestFactory
        factory = RequestFactory()
        request = factory.get('/api/0/projects/', HTTP_AUTHORIZATION='Basic abc123')

        assert get_auth_token_from_request(request) is None

    def test_handles_malformed_header(self):
        from django.test import RequestFactory
        factory = RequestFactory()
        request = factory.get('/api/0/projects/', HTTP_AUTHORIZATION='Bearer')

        # Returns None for malformed header (no token after 'Bearer ')
        assert get_auth_token_from_request(request) is None


# ============== URL Tests ==============

class TestURLConfiguration:
    """Tests for URL routing"""

    def test_url_patterns_exist(self):
        from bugsink_sentry_compat.urls import urlpatterns

        assert len(urlpatterns) == 3

        # Check paths
        paths = [str(p.pattern) for p in urlpatterns]
        assert any('organizations' in p for p in paths)
        assert any('issues' in p for p in paths)
