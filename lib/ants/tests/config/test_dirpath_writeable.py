# (C) Crown Copyright, Met Office. All rights reserved.
#
# This file is part of ANTS and is released under the BSD 3-Clause license.
# See LICENSE.txt in the root of the repository for full licensing details.

# This file was created with the assistance of Met Office Github Copilot.

import os
import stat
import tempfile
import unittest.mock as mock

import ants.tests
from ants.config import dirpath_writeable


class TestDirpathWriteable(ants.tests.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.dirpath = temp_dir.name
        self.filepath = os.path.join(self.dirpath, "file.nc")
        self.msg = "You do not have read-write-execute permissions to"

        # Store the original permissions
        self.mode = os.stat(self.dirpath).st_mode

        # Restore the original permissions
        self.addCleanup(os.chmod, self.dirpath, self.mode)

    def test_read_execute_only(self):
        """
        Make the directory path read-execute only. This directory does exist
        and should raise an error as the user does not have write
        permissions.

        Running as root may cause this test to fail as permission
        checks are bypassed.
        """
        # Change the directory permissions for the user
        os.chmod(self.dirpath, stat.S_IRUSR | stat.S_IXUSR)

        with self.assertRaisesRegex(IOError, self.msg):
            dirpath_writeable(self.filepath)

    def test_read_write_only(self):
        """
        Make the directory path read-write only. Without execute permissions,
        a file cannot be made.
        """
        # Change the directory permissions for the user
        os.chmod(self.dirpath, stat.S_IRUSR | stat.S_IWUSR)

        with self.assertRaisesRegex(IOError, self.msg):
            dirpath_writeable(self.filepath)

    def test_write_execute_only(self):
        """
        Make the directory path write-execute. It is possible to create
        a file in this case, however we enforce stricter conditions of
        also being able to read.
        """
        # Change the directory permissions to write and execute for the user
        os.chmod(self.dirpath, stat.S_IXUSR | stat.S_IWUSR)

        with self.assertRaisesRegex(IOError, self.msg):
            dirpath_writeable(self.filepath)

    def test_read_write_execute(self):
        """
        Make the directory path read-write-execute, which is allowed.
        """
        # Change the directory permissions to read, write, execute
        os.chmod(self.dirpath, stat.S_IRUSR | stat.S_IXUSR | stat.S_IWUSR)

        expected = os.path.realpath(self.filepath)
        result = dirpath_writeable(self.filepath)
        self.assertEqual(result, expected)

    def test_make_dirs(self):
        """
        Check that missing parent directories are created.
        """

        new_dirpath = os.path.join(self.dirpath, "parent", "child")
        new_filepath = os.path.join(new_dirpath, "file.nc")
        expected = os.path.realpath(new_filepath)
        self.assertFalse(os.path.exists(new_dirpath))

        result = dirpath_writeable(new_filepath)
        self.assertTrue(os.path.isdir(new_dirpath))
        self.assertEqual(result, expected)

    def test_expands_environment_variables(self):
        """
        Test that environmental variables are expanded.
        """
        with mock.patch.dict(os.environ, {"ANTS_TEST_DIR": self.dirpath}):
            result = dirpath_writeable(os.path.join("$ANTS_TEST_DIR", "file.nc"))
        self.assertEqual(result, os.path.realpath(self.filepath))

    def test_expands_home_directory(self):
        """Test that '~' is expanded to the user's home directory."""
        with mock.patch.dict(os.environ, {"HOME": self.dirpath}):
            result = dirpath_writeable(os.path.join("~", "file.nc"))
        self.assertEqual(result, os.path.realpath(self.filepath))

    def test_resolves_symlinks(self):
        """Test that symbolic links in the path are resolved."""

        real_dirpath = os.path.join(self.dirpath, "real")
        # Create a child directory of the parent temporary directory
        os.mkdir(real_dirpath)
        link_dirpath = os.path.join(self.dirpath, "link")
        os.symlink(real_dirpath, link_dirpath)

        result = dirpath_writeable(os.path.join(link_dirpath, "file.nc"))
        expected = os.path.realpath(os.path.join(real_dirpath, "file.nc"))
        self.assertEqual(result, expected)
