// SPDX-License-Identifier: GPL-3.0-or-later
#include "eq.h"
#include <QCoreApplication>
#include <sys/stat.h>

int main(int argc, char **argv)
{
    umask(0077);
    QCoreApplication app(argc, argv);
    return Equalizer::initializePanels() ? 0 : 1;
}
