## After install

```
> {{tool}}@1.4.0 postinstall
> node scripts/postinstall.js

  {{tool}} installed.

  To make {{tool}} available in every shell, add it to your startup file:

      echo 'export PATH="'"$PWD"'/bin:$PATH"' >> ~/.bashrc
      echo 'source '"$PWD"'/bin/{{tool}}-completion.sh' >> ~/.bashrc

  Then open a new terminal. Done!
```
